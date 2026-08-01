import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:bpsc_prep/features/quiz/domain/models/chapter.dart';
import 'package:bpsc_prep/features/quiz/domain/models/quiz_settings.dart';
import 'package:bpsc_prep/features/quiz/domain/models/study_mode.dart';
import 'package:bpsc_prep/features/quiz/presentation/pages/quiz_page.dart';
import 'package:bpsc_prep/features/quiz/presentation/providers/quiz_providers.dart';

class QuizSettingsPage extends ConsumerStatefulWidget {
  final Chapter chapter;
  final String? topic;

  const QuizSettingsPage({
    super.key,
    required this.chapter,
    this.topic,
  });

  @override
  ConsumerState<QuizSettingsPage> createState() => _QuizSettingsPageState();
}

class _QuizSettingsPageState extends ConsumerState<QuizSettingsPage> {
  late TextEditingController questionController;
  late TextEditingController timeController;

  bool unlimitedTime = false;
  bool randomOrder = true;

  @override
  void initState() {
    super.initState();

    questionController = TextEditingController(text: "10");
    timeController = TextEditingController(text: "30");
  }

  @override
  void dispose() {
    questionController.dispose();
    timeController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final questionsAsync = ref.watch(
      questionsForRunProvider(
        (chapterId: widget.chapter.id, topic: widget.topic),
      ),
    );

    return Scaffold(
      appBar: AppBar(
        title: Text(widget.topic ?? widget.chapter.name),
      ),
      body: questionsAsync.when(
        loading: () => const Center(
          child: CircularProgressIndicator(),
        ),
        error: (error, stackTrace) => Center(
          child: Text(error.toString()),
        ),
        data: (questions) => _buildForm(context, questions.length),
      ),
    );
  }

  Widget _buildForm(BuildContext context, int totalQuestions) {
    // Keep the field's current value within range now that the real count
    // is known (it starts at the "10" default above).
    final currentValue = int.tryParse(questionController.text) ?? 10;
    if (totalQuestions > 0 && currentValue > totalQuestions) {
      questionController.text = totalQuestions.toString();
    }

    return Padding(
      padding: const EdgeInsets.all(20),
      child: ListView(
        children: [
          Text(
            widget.topic ?? widget.chapter.name,
            style: const TextStyle(
              fontSize: 28,
              fontWeight: FontWeight.bold,
            ),
          ),

          const SizedBox(height: 8),

          Text(
            "$totalQuestions Questions Available",
            style: TextStyle(
              fontSize: 16,
              color: Colors.grey.shade700,
            ),
          ),

          const SizedBox(height: 30),

          const Text(
            "Configure Quiz",
            style: TextStyle(
              fontSize: 22,
              fontWeight: FontWeight.bold,
            ),
          ),

          const SizedBox(height: 25),

          _buildNumberField(
            title: "Questions",
            controller: questionController,
            min: totalQuestions > 0 ? 1 : 0,
            max: totalQuestions > 0 ? totalQuestions : 1,
          ),

          const SizedBox(height: 20),

          _buildNumberField(
            title: "Time (Minutes)",
            controller: timeController,
            min: 1,
            max: 300,
            enabled: !unlimitedTime,
          ),

          CheckboxListTile(
            contentPadding: EdgeInsets.zero,
            value: unlimitedTime,
            title: const Text("Unlimited Time"),
            onChanged: (value) {
              setState(() {
                unlimitedTime = value ?? false;
              });
            },
          ),

          const Divider(height: 40),

          const Text(
            "Question Order",
            style: TextStyle(
              fontSize: 18,
              fontWeight: FontWeight.bold,
            ),
          ),

          RadioListTile<bool>(
            title: const Text("Random"),
            value: true,
            groupValue: randomOrder,
            onChanged: (value) {
              setState(() {
                randomOrder = value!;
              });
            },
          ),

          RadioListTile<bool>(
            title: const Text("Chronological (Exam Year)"),
            value: false,
            groupValue: randomOrder,
            onChanged: (value) {
              setState(() {
                randomOrder = value!;
              });
            },
          ),

          const SizedBox(height: 30),

          FilledButton(
            onPressed: totalQuestions == 0
                ? null
                : () {
                    final settings = QuizSettings(
                      questionCount: int.parse(questionController.text),
                      timer: unlimitedTime
                          ? null
                          : Duration(
                              minutes: int.parse(timeController.text),
                            ),
                      randomOrder: randomOrder,
                    );

                    Navigator.push(
                      context,
                      MaterialPageRoute(
                        builder: (_) => QuizPage(
                          chapter: widget.chapter,
                          mode: StudyMode.quiz,
                          settings: settings,
                          topic: widget.topic,
                        ),
                      ),
                    );
                  },
            child: const Padding(
              padding: EdgeInsets.symmetric(vertical: 16),
              child: Text("Start Quiz"),
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildNumberField({
    required String title,
    required TextEditingController controller,
    required int min,
    required int max,
    bool enabled = true,
  }) {
    return Card(
      elevation: 2,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(18),
      ),
      child: Padding(
        padding: const EdgeInsets.all(20),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              title,
              style: const TextStyle(
                fontSize: 18,
                fontWeight: FontWeight.bold,
              ),
            ),

            const SizedBox(height: 16),

            TextField(
              controller: controller,
              enabled: enabled,
              keyboardType: TextInputType.number,
              decoration: InputDecoration(
                hintText: "Enter $title",
                border: OutlineInputBorder(
                  borderRadius: BorderRadius.circular(14),
                ),
              ),
              onChanged: (value) {
                if (value.isEmpty) return;

                int? number = int.tryParse(value);

                if (number == null) return;

                if (number < min) {
                  controller.text = min.toString();
                } else if (number > max) {
                  controller.text = max.toString();
                }

                controller.selection = TextSelection.fromPosition(
                  TextPosition(offset: controller.text.length),
                );
              },
            ),

            const SizedBox(height: 10),

            Text(
              "Allowed: $min - $max",
              style: TextStyle(
                color: Colors.grey.shade600,
              ),
            ),
          ],
        ),
      ),
    );
  }
}
