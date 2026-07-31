class ImportQuestion {
  final String subject;
  final String chapter;
  final String question;
  final List<dynamic> options;
  final String answer;
  final String explanation;
  final List<dynamic> exam;
  final String? imagePath;

  ImportQuestion({
    required this.subject,
    required this.chapter,
    required this.question,
    required this.options,
    required this.answer,
    required this.explanation,
    required this.exam,
    required this.imagePath,
  });

  factory ImportQuestion.fromJson(Map<String, dynamic> json) {
    return ImportQuestion(
      subject: json['subject'] ?? '',
      chapter: json['chapter'] ?? '',
      question: json['question'] ?? '',
      options: List<dynamic>.from(json['options'] ?? []),
      answer: json['answer'] ?? '',
      explanation: json['explanation'] ?? '',
      exam: List<dynamic>.from(json['exam'] ?? []),
      imagePath: json['image_path'],
    );
  }
}