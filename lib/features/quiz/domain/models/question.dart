class Question {
  final int id;
  final int subjectId;
  final int chapterId;

  final String question;

  // Every playable question has at least 2 real options (enforced at
  // import time), so A/B are required. C/D/E are nullable -- a question may
  // genuinely have only 2, 3, or 4 real options; nulls are never rendered,
  // never padded to a fixed count. See `options` below.
  final String optionA;
  final String optionB;
  final String? optionC;
  final String? optionD;
  final String? optionE;

  /// "A", "B", "C", "D", or "E"
  final String correctAnswer;

  final String explanation;

  final String? imagePath;

  final int? year;

  final String? exam;

  final bool isPreviousYear;

  const Question({
    required this.id,
    required this.subjectId,
    required this.chapterId,
    required this.question,
    required this.optionA,
    required this.optionB,
    this.optionC,
    this.optionD,
    this.optionE,
    required this.correctAnswer,
    required this.explanation,
    this.imagePath,
    this.year,
    this.exam,
    this.isPreviousYear = false,
  });

  /// Only the options that actually exist, in order -- length is always
  /// between 2 and 5. The UI must iterate this instead of ever assuming a
  /// fixed count of four.
  List<String> get options => [
        optionA,
        optionB,
        if (optionC != null) optionC!,
        if (optionD != null) optionD!,
        if (optionE != null) optionE!,
      ];

  bool get hasExplanation => explanation.trim().isNotEmpty;

  int get correctAnswerIndex {
    switch (correctAnswer.trim().toUpperCase()) {
      case 'A':
        return 0;
      case 'B':
        return 1;
      case 'C':
        return 2;
      case 'D':
        return 3;
      case 'E':
        return 4;
      default:
        return -1;
    }
  }
}
