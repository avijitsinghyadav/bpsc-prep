class Question {
  final int id;
  final int subjectId;
  final int chapterId;

  final String question;

  final List<String> options;

  final int correctAnswerIndex;

  final String explanation;

  final String? imagePath;

  final int? examYear;

  final String? examName;

  const Question({
    required this.id,
    required this.subjectId,
    required this.chapterId,
    required this.question,
    required this.options,
    required this.correctAnswerIndex,
    required this.explanation,
    this.imagePath,
    this.examYear,
    this.examName,
  });
}