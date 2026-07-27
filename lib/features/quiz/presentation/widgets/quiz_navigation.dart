import 'package:flutter/material.dart';

class QuizNavigation extends StatelessWidget {

  final bool previousEnabled;
  final bool nextEnabled;
  final bool isLastQuestion;

  final VoidCallback onPrevious;
  final VoidCallback onNext;

  const QuizNavigation({
    super.key,
    required this.previousEnabled,
    required this.nextEnabled,
    required this.isLastQuestion,
    required this.onPrevious,
    required this.onNext,
  });

  @override
  Widget build(BuildContext context) {

    return SafeArea(

      minimum: const EdgeInsets.all(16),

      child: Row(

        children: [

          Expanded(

            child: ElevatedButton(

              onPressed:
                  previousEnabled
                      ? onPrevious
                      : null,

              child: const Text("Previous"),

            ),

          ),

          const SizedBox(width: 16),

          Expanded(

            child: ElevatedButton(

              onPressed: onNext,

              child: Text(
                isLastQuestion
                    ? "Finish"
                    : "Next",
              ),

            ),

          ),

        ],

      ),

    );
  }
}