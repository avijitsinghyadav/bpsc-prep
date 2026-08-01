import 'package:flutter/material.dart';

class OptionButton extends StatelessWidget {
  final String text;

  /// 0-based position among the question's real options -- used to derive
  /// the A/B/C/D/E label. Never hardcoded per-widget; the caller just loops
  /// over however many real options exist (2-5).
  final int index;

  final bool isSelected;
  final bool isCorrect;
  final bool hasAnswered;
  final VoidCallback? onTap;

  const OptionButton({
    super.key,
    required this.text,
    required this.index,
    required this.isSelected,
    required this.isCorrect,
    required this.hasAnswered,
    required this.onTap,
  });

  String get _label => String.fromCharCode(0x41 + index); // A, B, C, D, E...

  @override
  Widget build(BuildContext context) {
    Color backgroundColor = Colors.white;
    Color borderColor = Colors.grey.shade400;
    Color labelColor = Colors.grey.shade700;
    Widget leading = CircleAvatar(
      radius: 14,
      backgroundColor: Colors.grey.shade200,
      child: Text(
        _label,
        style: TextStyle(
          color: labelColor,
          fontWeight: FontWeight.bold,
        ),
      ),
    );

    // Feedback (correct answer always highlighted, wrong selection marked)
    // applies the same way regardless of Practice or Quiz mode -- the
    // difference between the two modes is whether the answer can still be
    // changed afterwards (handled by the caller's onTap/lock logic), not
    // how feedback is drawn.
    if (hasAnswered) {
      if (isCorrect) {
        backgroundColor = Colors.green.shade50;
        borderColor = Colors.green;
        leading = const CircleAvatar(
          radius: 14,
          backgroundColor: Colors.green,
          child: Icon(Icons.check, color: Colors.white, size: 18),
        );
      } else if (isSelected) {
        backgroundColor = Colors.red.shade50;
        borderColor = Colors.red;
        leading = const CircleAvatar(
          radius: 14,
          backgroundColor: Colors.red,
          child: Icon(Icons.close, color: Colors.white, size: 18),
        );
      }
    } else if (isSelected) {
      backgroundColor = Colors.blue.shade50;
      borderColor = Colors.blue;
    }

    return Padding(
      padding: const EdgeInsets.only(bottom: 12),
      child: OutlinedButton(
        onPressed: onTap,
        style: OutlinedButton.styleFrom(
          minimumSize: const Size(double.infinity, 56),
          alignment: Alignment.centerLeft,
          backgroundColor: backgroundColor,
          padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 12),
          side: BorderSide(
            color: borderColor,
            width: 1.5,
          ),
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(18),
          ),
        ),
        child: Row(
          crossAxisAlignment: CrossAxisAlignment.center,
          children: [
            leading,
            const SizedBox(width: 14),
            Expanded(
              child: Text(
                text,
                softWrap: true,
                style: const TextStyle(
                  fontSize: 16,
                  color: Colors.black,
                  height: 1.35,
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }
}
