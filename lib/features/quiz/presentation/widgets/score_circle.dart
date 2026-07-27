import 'package:flutter/material.dart';
import 'package:percent_indicator/circular_percent_indicator.dart';

class ScoreCircle extends StatelessWidget {
  final double percentage;
  final int correct;
  final int total;

  const ScoreCircle({
    super.key,
    required this.percentage,
    required this.correct,
    required this.total,
  });

  Color get progressColor {
    if (percentage >= 80) {
      return Colors.green;
    } else if (percentage >= 60) {
      return Colors.orange;
    }
    return Colors.red;
  }

  String get message {
    if (percentage >= 90) return "Excellent!";
    if (percentage >= 75) return "Great Job!";
    if (percentage >= 60) return "Good Work!";
    if (percentage >= 40) return "Keep Practicing!";
    return "Don't Give Up!";
  }

  @override
  Widget build(BuildContext context) {
    return Column(
      children: [
        CircularPercentIndicator(
          radius: 75,
          lineWidth: 12,
          animation: true,
          animationDuration: 1200,
          percent: percentage / 100,
          circularStrokeCap: CircularStrokeCap.round,
          progressColor: progressColor,
          backgroundColor: Colors.grey.shade300,
          center: Column(
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              Text(
                "${percentage.toStringAsFixed(0)}%",
                style: const TextStyle(
                  fontSize: 30,
                  fontWeight: FontWeight.bold,
                ),
              ),
              Text(
                "$correct/$total",
                style: const TextStyle(
                  fontSize: 14,
                ),
              ),
            ],
          ),
        ),

        const SizedBox(height: 20),

        Text(
          message,
          style: TextStyle(
            fontSize: 22,
            fontWeight: FontWeight.bold,
            color: progressColor,
          ),
        ),
      ],
    );
  }
}