import 'package:flutter/material.dart';
import 'package:bpsc_prep/features/quiz/data/repositories/question_repository_impl.dart';
import 'package:bpsc_prep/features/quiz/domain/models/chapter.dart';
import 'package:bpsc_prep/features/quiz/domain/models/question.dart';
import 'package:bpsc_prep/features/quiz/presentation/widgets/explanation_card.dart';
import 'package:bpsc_prep/features/quiz/presentation/widgets/question_header.dart';
import 'package:bpsc_prep/features/quiz/presentation/widgets/option_button.dart';
import 'package:bpsc_prep/features/quiz/domain/models/study_mode.dart';
import 'package:bpsc_prep/features/quiz/domain/models/quiz_settings.dart';
import 'package:bpsc_prep/features/quiz/presentation/pages/quiz_result_page.dart';
import 'dart:async';
import 'package:bpsc_prep/features/quiz/presentation/widgets/quiz_timer.dart';
import 'package:bpsc_prep/features/quiz/presentation/widgets/quiz_navigation.dart';
import 'package:bpsc_prep/features/quiz/presentation/pages/practice_completed_page.dart';

class QuizPage extends StatefulWidget {
  final Chapter chapter;
  final StudyMode mode;
  final QuizSettings? settings;

  const QuizPage({
    super.key,
    required this.chapter,
    required this.mode,
    this.settings,
  });

  @override
  State<QuizPage> createState() => _QuizPageState();
}

class _QuizPageState extends State<QuizPage> {
  late List<Question> questions;

  int currentQuestionIndex = 0;

  // Key = Question ID
  // Value = Selected Option Index
  final Map<int, int> selectedAnswers = {};
  Timer? quizTimer;
  Duration? remainingTime;

  Future<void> _showTimeUpDialog() async {
  if (!mounted) return;

        showDialog(
            context: context,
            barrierDismissible: false,
            builder: (_) => AlertDialog(
            shape: RoundedRectangleBorder(
                borderRadius: BorderRadius.circular(16),
            ),
            content: Column(
                mainAxisSize: MainAxisSize.min,
                children: const [
                Icon(
                    Icons.timer_off,
                    color: Colors.red,
                    size: 60,
                ),
                SizedBox(height: 16),
                Text(
                    "Time's Up!",
                    style: TextStyle(
                    fontSize: 24,
                    fontWeight: FontWeight.bold,
                    ),
                ),
                SizedBox(height: 12),
                Text(
                    "Your quiz has been submitted automatically.",
                    textAlign: TextAlign.center,
                ),
                ],
            ),
            ),
        );
    }

    

@override
void initState() {
  super.initState();

  questions = QuestionRepositoryImpl()
      .getQuestionsByChapter(widget.chapter.id);

  if (widget.mode == StudyMode.quiz && widget.settings != null) {
    questions.shuffle();

    if (widget.settings!.questionCount < questions.length) {
      questions = questions
          .take(widget.settings!.questionCount)
          .toList();
    }

    if (widget.settings!.timer != null) {
      remainingTime = widget.settings!.timer;
      _startTimer();
    }
  }
}

void _startTimer() {
  quizTimer = Timer.periodic(
    const Duration(seconds: 1),
    (timer) async {
      if (remainingTime!.inSeconds == 0) {
        timer.cancel();

        await _showTimeUpDialog();

        await Future.delayed(const Duration(seconds: 2));

        if (!mounted) return;

        Navigator.of(context, rootNavigator: true).pop();

        _finishQuiz();

        return;
      }

      setState(() {
        remainingTime =
            remainingTime! - const Duration(seconds: 1);
      });
    },
  );
}

String formatTime(Duration duration) {
  final minutes =
      duration.inMinutes.remainder(60).toString().padLeft(2, '0');

  final seconds =
      duration.inSeconds.remainder(60).toString().padLeft(2, '0');

  final hours =
      duration.inHours.toString().padLeft(2, '0');

  if (duration.inHours > 0) {
    return "$hours:$minutes:$seconds";
  }

  return "$minutes:$seconds";
}

void _finishQuiz() {
  quizTimer?.cancel();

  if (!mounted) return;

  if (widget.mode == StudyMode.practice) {
    Navigator.pushReplacement(
      context,
      MaterialPageRoute(
        builder: (_) => PracticeCompletedPage(
          chapterName: widget.chapter.name,
          totalQuestions: questions.length,
        ),
      ),
    );
  } else {
    Navigator.pushReplacement(
      context,
      MaterialPageRoute(
        builder: (_) => QuizResultPage(
          chapter: widget.chapter,
          questions: questions,
          selectedAnswers: selectedAnswers,
        ),
      ),
    );
  }
}

@override
void dispose() {
  quizTimer?.cancel();
  super.dispose();
}


  @override
  Widget build(BuildContext context) {
    if (questions.isEmpty) {
      return Scaffold(
        appBar: AppBar(
          title: Text(widget.chapter.name),
        ),
        body: const Center(
          child: Text(
            'No Questions Found',
            style: TextStyle(fontSize: 18),
          ),
        ),
      );
    }

    final question = questions[currentQuestionIndex];
    final selectedIndex = selectedAnswers[question.id];

    return Scaffold(
     appBar: AppBar(
        title: Text(widget.chapter.name),
        actions: [
                QuizTimer(
                remainingTime: remainingTime,
                formatTime: formatTime,
                ),

            ],
        ),
      body: SafeArea(
        child: SingleChildScrollView(
          padding: const EdgeInsets.all(20),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              QuestionHeader(
                currentQuestion: currentQuestionIndex + 1,
                totalQuestions: questions.length,
                question: question.question,
              ),

              const SizedBox(height: 30),

             ...question.options.asMap().entries.map((entry) {
                final index = entry.key;
                final option = entry.value;

                return OptionButton(
                    text: option,
                    isSelected: selectedIndex == index,
                    isCorrect: index == question.correctAnswerIndex,
                    hasAnswered: selectedIndex != null,
                    mode: widget.mode,
                    onTap: () {
                    // In Practice Mode, once answered, don't allow changing the answer.
                    if (widget.mode == StudyMode.practice &&
                        selectedAnswers.containsKey(question.id)) {
                        return;
                    }

                    // In Quiz Mode, always update the selected answer.
                    setState(() {
                        selectedAnswers[question.id] = index;
                    });
                    },
                );
                }),
                if (widget.mode == StudyMode.quiz &&
                selectedAnswers.containsKey(question.id))
            Padding(
                padding: const EdgeInsets.only(top: 8),
                child: Center(
                child: TextButton.icon(
                    onPressed: () {
                    setState(() {
                        selectedAnswers.remove(question.id);
                    });
                    },
                    icon: const Icon(Icons.clear),
                    label: const Text("Clear Selection"),
                ),
                ),
            ),

              if (widget.mode == StudyMode.practice &&
                selectedIndex != null) ...[
            const SizedBox(height: 24),
            ExplanationCard(
                explanation: question.explanation,
            ),
            ],
            ],
          ),
        ),
      ),
      bottomNavigationBar: QuizNavigation(
            previousEnabled: currentQuestionIndex > 0,

            nextEnabled: true,

            isLastQuestion: currentQuestionIndex == questions.length - 1,

            onPrevious: () {
                setState(() {
                currentQuestionIndex--;
                });
            },

            onNext: () {
                if (currentQuestionIndex < questions.length - 1) {
                setState(() {
                    currentQuestionIndex++;
                });
                } else {
                _finishQuiz();
                }
            },
        ),
    );
  }
}