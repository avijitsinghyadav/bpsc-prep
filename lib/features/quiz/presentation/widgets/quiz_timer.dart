import 'package:flutter/material.dart';

class QuizTimer extends StatelessWidget {

  final Duration? remainingTime;
  final String Function(Duration) formatTime;

  const QuizTimer({
    super.key,
    required this.remainingTime,
    required this.formatTime,
  });

  @override
  Widget build(BuildContext context) {

    if (remainingTime == null) {
      return const SizedBox.shrink();
    }

    Color color = Colors.green;

    if (remainingTime!.inSeconds <= 10) {
      color = Colors.red;
    } else if (remainingTime!.inMinutes < 1) {
      color = Colors.orange;
    }

    return Padding(
      padding: const EdgeInsets.only(right: 16),
      child: Center(
        child: Text(
          formatTime(remainingTime!),
          style: TextStyle(
            fontSize: 18,
            fontWeight: FontWeight.bold,
            color: color,
          ),
        ),
      ),
    );
  }
}