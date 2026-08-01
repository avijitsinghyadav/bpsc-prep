import 'package:flutter/material.dart';
import 'package:bpsc_prep/features/quiz/presentation/widgets/quiz_progress_bar.dart';

class QuestionHeader extends StatelessWidget {
  final int currentQuestion;
  final int totalQuestions;
  final String question;

  const QuestionHeader({
    super.key,
    required this.currentQuestion,
    required this.totalQuestions,
    required this.question,
  });

  @override
  Widget build(BuildContext context) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        QuizProgressBar(
          currentQuestion: currentQuestion,
          totalQuestions: totalQuestions,
        ),

        const SizedBox(height: 32),

        Text(
          question,
          softWrap: true,
          style: const TextStyle(
            fontSize: 20,
            fontWeight: FontWeight.bold,
            height: 1.35,
          ),
        ),
      ],
    );
  }
}