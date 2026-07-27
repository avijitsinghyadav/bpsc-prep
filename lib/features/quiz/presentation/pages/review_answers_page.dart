import 'package:flutter/material.dart';
import 'package:bpsc_prep/features/quiz/domain/models/question.dart';

class ReviewAnswersPage extends StatelessWidget {
  final List<Question> questions;
  final Map<int, int> selectedAnswers;

  const ReviewAnswersPage({
    super.key,
    required this.questions,
    required this.selectedAnswers,
  });

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text("Review Answers"),
      ),
      body: ListView.builder(
        padding: const EdgeInsets.all(16),
        itemCount: questions.length,
        itemBuilder: (context, index) {
          final question = questions[index];

          final selected =
              selectedAnswers[question.id];

          final correct =
              question.correctAnswerIndex;

        final bool isSkipped = selected == null;

        final bool isCorrect =
            selected == correct;

        String status;

        Color statusColor;

        IconData statusIcon;

        if (isSkipped) {
        status = "Not Attempted";
        statusColor = Colors.orange;
        statusIcon = Icons.remove_circle;
        } else if (isCorrect) {
        status = "Correct";
        statusColor = Colors.green;
        statusIcon = Icons.check_circle;
        } else {
        status = "Incorrect";
        statusColor = Colors.red;
        statusIcon = Icons.cancel;
        }

          return Card(
            margin: const EdgeInsets.only(bottom: 20),
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: Column(
                crossAxisAlignment:
                    CrossAxisAlignment.start,
                children: [

                 Row(
                    crossAxisAlignment:
                        CrossAxisAlignment.start,
                    children: [

                        Expanded(
                        child: Text(
                            "Q${index + 1}. ${question.question}",
                            style: const TextStyle(
                            fontSize: 18,
                            fontWeight: FontWeight.bold,
                            ),
                        ),
                        ),

                        const SizedBox(width: 12),

                        Chip(
                        avatar: Icon(
                            statusIcon,
                            color: Colors.white,
                            size: 18,
                        ),
                        backgroundColor: statusColor,
                        label: Text(
                            status,
                            style: const TextStyle(
                            color: Colors.white,
                            fontWeight: FontWeight.bold,
                            ),
                        ),
                        ),

                    ],
                    ),

                    const SizedBox(height: 20),

                  Text(
                    "Your Answer",
                    style: TextStyle(
                      color: Colors.red.shade700,
                      fontWeight: FontWeight.bold,
                    ),
                  ),

                  const SizedBox(height: 8),

                  Text(
                    selected == null
                        ? "Not Attempted"
                        : question.options[selected],
                  ),

                  const SizedBox(height: 20),

                  const Text(
                    "Correct Answer",
                    style: TextStyle(
                      color: Colors.green,
                      fontWeight: FontWeight.bold,
                    ),
                  ),

                  const SizedBox(height: 8),

                  Text(
                    question.options[correct],
                  ),

                  const Divider(height: 32),

                  const Text(
                    "Explanation",
                    style: TextStyle(
                      fontWeight: FontWeight.bold,
                    ),
                  ),

                  const SizedBox(height: 8),

                  Text(question.explanation),
                ],
              ),
            ),
          );
        },
      ),
    );
  }
}