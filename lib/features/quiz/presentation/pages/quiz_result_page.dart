import 'package:flutter/material.dart';
import 'package:bpsc_prep/features/quiz/domain/models/question.dart';
import 'package:bpsc_prep/features/quiz/domain/models/chapter.dart';
import 'package:bpsc_prep/features/quiz/presentation/pages/review_answers_page.dart';
import 'package:bpsc_prep/features/quiz/presentation/widgets/score_circle.dart';
import 'package:bpsc_prep/features/quiz/presentation/widgets/stat_tile.dart';

class QuizResultPage extends StatelessWidget {
  final Chapter chapter;
  final List<Question> questions;
  final Map<int, int> selectedAnswers;

  const QuizResultPage({
    super.key,
    required this.chapter,
    required this.questions,
    required this.selectedAnswers,
  });

  @override
  Widget build(BuildContext context) {
    int correct = 0;

    for (final question in questions) {
      if (selectedAnswers[question.id] ==
          question.correctAnswerIndex) {
        correct++;
      }
    }

    final incorrect =
        selectedAnswers.length - correct;
    final attempted =
        selectedAnswers.length;

    final skipped =
        questions.length - selectedAnswers.length;

    final accuracy =
    (correct / questions.length) * 100;

    return Scaffold(
      appBar: AppBar(
        title: const Text("Quiz Result"),
      ),
     body: SafeArea(
       child: SingleChildScrollView(
        padding: const EdgeInsets.all(24),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.center,
          children: [
            const SizedBox(height: 30),

            const SizedBox(height: 20),

            Text(
              chapter.name,
              textAlign: TextAlign.center,
              style: const TextStyle(
                fontSize: 28,
                fontWeight: FontWeight.bold,
              ),
            ),

            const SizedBox(height: 30),

            ScoreCircle(
              percentage: accuracy,
              correct: correct,
              total: questions.length,
            ),

             const SizedBox(height: 30),

            StatTile(
                icon: Icons.edit,
                title: "Attempted",
                value: "$attempted",
                color: Colors.blue,
              ),

              const SizedBox(height: 12),

              StatTile(
                icon: Icons.check_circle,
                title: "Correct",
                value: "$correct",
                color: Colors.green,
              ),

              const SizedBox(height: 12),

              StatTile(
                icon: Icons.cancel,
                title: "Incorrect",
                value: "$incorrect",
                color: Colors.red,
              ),

              const SizedBox(height: 12),

              StatTile(
                icon: Icons.skip_next,
                title: "Skipped",
                value: "$skipped",
                color: Colors.orange,
              ),

              const SizedBox(height: 28),


           SizedBox(
  width: double.infinity,
  child: ElevatedButton.icon(
    style: ElevatedButton.styleFrom(
      minimumSize: const Size(double.infinity, 56),
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(14),
      ),
    ),
    onPressed: () {
      Navigator.push(
        context,
        MaterialPageRoute(
          builder: (_) => ReviewAnswersPage(
            questions: questions,
            selectedAnswers: selectedAnswers,
          ),
        ),
      );
    },
    icon: const Icon(Icons.visibility),
    label: const Text("Review Answers"),
  ),
),

const SizedBox(height: 12),

SizedBox(
  width: double.infinity,
  child: OutlinedButton.icon(
    style: OutlinedButton.styleFrom(
      minimumSize: const Size(double.infinity, 56),
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(14),
      ),
    ),
    onPressed: () {
      // TODO: Retry Quiz
    },
    icon: const Icon(Icons.refresh),
    label: const Text("Retry Quiz"),
  ),
),

const SizedBox(height: 12),

SizedBox(
  width: double.infinity,
  child: ElevatedButton.icon(
    icon: const Icon(Icons.home),
    label: const Text("Back to Home"),
    onPressed: () {
      Navigator.popUntil(
        context,
        (route) => route.isFirst,
      );
    },
  ),
),

const SizedBox(height: 20),
          ],
        ),
      ),
     ),
    );
  }
}