import 'package:flutter/material.dart';
import 'package:bpsc_prep/features/quiz/domain/models/study_mode.dart';

class OptionButton extends StatelessWidget {
  final String text;
  final bool isSelected;
  final bool isCorrect;
  final StudyMode mode;
  final VoidCallback? onTap;
  final bool hasAnswered;

  const OptionButton({
    super.key,
    required this.text,
    required this.isSelected,
    required this.isCorrect,
    required this.mode,
    required this.onTap,
    required this.hasAnswered,
  });

  @override
Widget build(BuildContext context) {
  Color backgroundColor = Colors.white;
  Color borderColor = Colors.grey;

  IconData? icon;

  if (mode == StudyMode.practice && hasAnswered) {
    if (isSelected || isCorrect) {
      if (isCorrect) {
        backgroundColor = Colors.green.shade100;
        borderColor = Colors.green;
        icon = Icons.check_circle;
      } else if (isSelected) {
        backgroundColor = Colors.red.shade100;
        borderColor = Colors.red;
        icon = Icons.cancel;
      }
    }
  } else {
    if (isSelected) {
      backgroundColor = Colors.blue.shade100;
      borderColor = Colors.blue;
    }
  }

  return Padding(
    padding: const EdgeInsets.only(bottom: 12),
    child: OutlinedButton(
      onPressed: onTap,
      style: OutlinedButton.styleFrom(
        minimumSize: const Size(double.infinity, 56),
        alignment: Alignment.centerLeft,
        backgroundColor: backgroundColor,
        side: BorderSide(
          color: borderColor,
          width: 1.5,
        ),
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(18),
        ),
      ),
      child: Row(
        children: [
          Expanded(
            child: Text(
              text,
              style: const TextStyle(
                fontSize: 16,
                color: Colors.black,
              ),
            ),
          ),
          if (icon != null)
            Icon(
              icon,
              color: isCorrect ? Colors.green : Colors.red,
            ),
        ],
      ),
    ),
  );
}
}