import 'package:bpsc_prep/features/quiz/domain/models/question.dart';

class QuestionModel extends Question {
  const QuestionModel({
    required super.id,
    required super.subjectId,
    required super.chapterId,
    required super.question,
    required super.optionA,
    required super.optionB,
    super.optionC,
    super.optionD,
    super.optionE,
    required super.correctAnswer,
    required super.explanation,
    super.imagePath,
    super.year,
    super.exam,
    super.isPreviousYear,
  });

  factory QuestionModel.fromMap(Map<String, dynamic> map) {
    return QuestionModel(
      id: map['id'] as int,
      subjectId: map['subject_id'] as int,
      chapterId: map['chapter_id'] as int,
      question: map['question'] as String,
      optionA: map['option_a'] as String,
      optionB: map['option_b'] as String,
      optionC: map['option_c'] as String?,
      optionD: map['option_d'] as String?,
      optionE: map['option_e'] as String?,
      correctAnswer: map['correct_answer'] as String,
      explanation: map['explanation'] as String? ?? '',
      imagePath: map['image_path'] as String?,
      year: map['year'] as int?,
      exam: map['exam'] as String?,
      isPreviousYear: map['is_previous_year'] == 1 ||
          map['is_previous_year'] == true,
    );
  }

  Map<String, dynamic> toMap() {
    return {
      'id': id,
      'subject_id': subjectId,
      'chapter_id': chapterId,
      'question': question,
      'option_a': optionA,
      'option_b': optionB,
      'option_c': optionC,
      'option_d': optionD,
      'option_e': optionE,
      'correct_answer': correctAnswer,
      'explanation': explanation,
      'image_path': imagePath,
      'year': year,
      'exam': exam,
      'is_previous_year': isPreviousYear,
    };
  }
}
