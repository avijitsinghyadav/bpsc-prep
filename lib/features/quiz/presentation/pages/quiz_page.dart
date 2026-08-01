import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:bpsc_prep/features/quiz/domain/models/chapter.dart';
import 'package:bpsc_prep/features/quiz/domain/models/question.dart';
import 'package:bpsc_prep/features/quiz/presentation/providers/quiz_providers.dart';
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

class QuizPage extends ConsumerStatefulWidget {
  final Chapter chapter;
  final StudyMode mode;
  final QuizSettings? settings;
  final String? topic;

  const QuizPage({
    super.key,
    required this.chapter,
    required this.mode,
    this.settings,
    this.topic,
  });

  @override
  ConsumerState<QuizPage> createState() => _QuizPageState();
}

class _QuizPageState extends ConsumerState<QuizPage> {
  List<Question>? questions;
  bool _prepared = false;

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

  /// Applies the once-per-run transformations (shuffle/limit/timer) that
  /// previously ran synchronously in initState against dummy data. Now that
  /// questions load asynchronously from Drift, this runs once, the first
  /// time the provider resolves, rather than on every rebuild.
  void _prepareQuestions(List<Question> loaded) {
    var prepared = List<Question>.from(loaded);

    if (widget.mode == StudyMode.quiz && widget.settings != null) {
      prepared.shuffle();

      if (widget.settings!.questionCount < prepared.length) {
        prepared = prepared.take(widget.settings!.questionCount).toList();
      }

      if (widget.settings!.timer != null) {
        remainingTime = widget.settings!.timer;
        _startTimer();
      }
    }

    questions = prepared;
    _prepared = true;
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
          remainingTime = remainingTime! - const Duration(seconds: 1);
        });
      },
    );
  }

  String formatTime(Duration duration) {
    final minutes =
        duration.inMinutes.remainder(60).toString().padLeft(2, '0');

    final seconds =
        duration.inSeconds.remainder(60).toString().padLeft(2, '0');

    final hours = duration.inHours.toString().padLeft(2, '0');

    if (duration.inHours > 0) {
      return "$hours:$minutes:$seconds";
    }

    return "$minutes:$seconds";
  }

  void _finishQuiz() {
    quizTimer?.cancel();

    if (!mounted) return;

    final loadedQuestions = questions ?? const [];

    if (widget.mode == StudyMode.practice) {
      Navigator.pushReplacement(
        context,
        MaterialPageRoute(
          builder: (_) => PracticeCompletedPage(
            chapterName: widget.chapter.name,
            totalQuestions: loadedQuestions.length,
          ),
        ),
      );
    } else {
      Navigator.pushReplacement(
        context,
        MaterialPageRoute(
          builder: (_) => QuizResultPage(
            chapter: widget.chapter,
            questions: loadedQuestions,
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
    final questionsAsync = ref.watch(
      questionsForRunProvider(
        (chapterId: widget.chapter.id, topic: widget.topic),
      ),
    );

    return questionsAsync.when(
      loading: () => Scaffold(
        appBar: AppBar(title: Text(widget.topic ?? widget.chapter.name)),
        body: const Center(child: CircularProgressIndicator()),
      ),
      error: (error, stackTrace) => Scaffold(
        appBar: AppBar(title: Text(widget.topic ?? widget.chapter.name)),
        body: Center(child: Text(error.toString())),
      ),
      data: (loaded) {
        if (!_prepared) {
          _prepareQuestions(loaded);
        }

        return _buildQuiz(context);
      },
    );
  }

  Widget _buildQuiz(BuildContext context) {
    final currentQuestions = questions ?? const [];

    if (currentQuestions.isEmpty) {
      return Scaffold(
        appBar: AppBar(
          title: Text(widget.topic ?? widget.chapter.name),
        ),
        body: const Center(
          child: Text(
            'No Questions Found',
            style: TextStyle(fontSize: 18),
          ),
        ),
      );
    }

    final question = currentQuestions[currentQuestionIndex];
    final selectedIndex = selectedAnswers[question.id];

    return Scaffold(
      appBar: AppBar(
        title: Text(widget.topic ?? widget.chapter.name),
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
                totalQuestions: currentQuestions.length,
                question: question.question,
              ),

              const SizedBox(height: 30),

              // Never assumes a fixed option count -- renders exactly as
              // many OptionButtons as this question actually has (2-5).
              ...question.options.asMap().entries.map((entry) {
                final index = entry.key;
                final option = entry.value;

                return OptionButton(
                  text: option,
                  index: index,
                  isSelected: selectedIndex == index,
                  isCorrect: index == question.correctAnswerIndex,
                  hasAnswered: selectedIndex != null,
                  onTap: () {
                    // Quiz Mode locks the answer the moment one is picked --
                    // it behaves like a real exam. Practice Mode never
                    // locks: tapping a different option always changes the
                    // answer and immediately updates the feedback below, so
                    // it stays useful for learning.
                    if (widget.mode == StudyMode.quiz &&
                        selectedAnswers.containsKey(question.id)) {
                      return;
                    }

                    setState(() {
                      selectedAnswers[question.id] = index;
                    });
                  },
                );
              }),

              // Feedback + explanation show as soon as an answer is picked,
              // in both modes -- the correct option is always revealed, even
              // when the selection was wrong.
              if (selectedIndex != null) ...[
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

        isLastQuestion: currentQuestionIndex == currentQuestions.length - 1,

        onPrevious: () {
          setState(() {
            currentQuestionIndex--;
          });
        },

        onNext: () {
          if (currentQuestionIndex < currentQuestions.length - 1) {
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
