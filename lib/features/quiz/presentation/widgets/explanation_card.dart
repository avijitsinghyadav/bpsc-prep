import 'package:flutter/material.dart';

class ExplanationCard extends StatelessWidget {
  final String explanation;

  const ExplanationCard({
    super.key,
    required this.explanation,
  });

  /// The dataset's explanations are extracted from PDF text: every original
  /// PDF line ends in a single `\n`, but none of them contain a genuine
  /// blank-line paragraph break (`\n\n`) -- verified directly against
  /// assets/data/questions_verified.json (0 occurrences). Rendering those
  /// single `\n`s as hard line breaks (the previous behavior -- a bare
  /// `Text(explanation)`) chops the explanation into short, uneven lines
  /// that match the PDF's original page width instead of wrapping naturally
  /// to the device's screen width, which is what "loses line breaks" meant
  /// in practice: the visual structure came from the PDF's layout, not from
  /// any real paragraph structure in the text.
  ///
  /// This collapses single newlines into spaces (so the text wraps
  /// naturally) while still treating a genuine `\n\n`+ as a real paragraph
  /// break, in case a future dataset update contains one.
  static List<String> _paragraphs(String raw) {
    final normalized = raw.replaceAll('\r\n', '\n').trim();

    if (normalized.isEmpty) return const [];

    return normalized
        .split(RegExp(r'\n{2,}'))
        .map(
          (paragraph) => paragraph
              .split('\n')
              .map((line) => line.trim())
              .where((line) => line.isNotEmpty)
              .join(' '),
        )
        .where((paragraph) => paragraph.isNotEmpty)
        .toList();
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final colorScheme = theme.colorScheme;
    final paragraphs = _paragraphs(explanation);

    return Card(
      margin: const EdgeInsets.only(top: 20),
      color: colorScheme.primaryContainer,
      elevation: 2,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(18),
      ),
      child: Padding(
        padding: const EdgeInsets.all(18),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Icon(
                  Icons.lightbulb_rounded,
                  color: colorScheme.primary,
                  size: 22,
                ),
                const SizedBox(width: 8),
                Text(
                  'Explanation',
                  style: theme.textTheme.titleMedium?.copyWith(
                    color: colorScheme.onPrimaryContainer,
                    fontWeight: FontWeight.bold,
                  ),
                ),
              ],
            ),

            const SizedBox(height: 14),

            if (paragraphs.isEmpty)
              Text(
                'Explanation not available.',
                style: theme.textTheme.bodyLarge?.copyWith(
                  color: colorScheme.onPrimaryContainer,
                  fontStyle: FontStyle.italic,
                  height: 1.6,
                ),
              )
            else
              for (var i = 0; i < paragraphs.length; i++) ...[
                if (i > 0) const SizedBox(height: 12),
                Text(
                  paragraphs[i],
                  softWrap: true,
                  style: theme.textTheme.bodyLarge?.copyWith(
                    color: colorScheme.onPrimaryContainer,
                    height: 1.6,
                  ),
                ),
              ],
          ],
        ),
      ),
    );
  }
}
