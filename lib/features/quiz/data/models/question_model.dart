import 'package:bpsc_prep/features/quiz/domain/models/question.dart';

class QuestionModel extends Question {
  const QuestionModel({
    required super.id,
    required super.subjectId,
    required super.chapterId,
    required super.question,
    required super.options,
    required super.correctAnswerIndex,
    required super.explanation,
    super.imagePath,
    super.examYear,
    super.examName,
  });

  factory QuestionModel.fromMap(Map<String, dynamic> map) {
    return QuestionModel(
      id: map['id'] as int,
      subjectId: map['subject_id'] as int,
      chapterId: map['chapter_id'] as int,
      question: map['question'] as String,
      options: [
        map['option_a'] as String,
        map['option_b'] as String,
        map['option_c'] as String,
        map['option_d'] as String,
      ],
      correctAnswerIndex: map['correct_answer_index'] as int,
      explanation: map['explanation'] as String? ?? '',
      imagePath: map['image_path'] as String?,
      examYear: map['exam_year'] as int?,
      examName: map['exam_name'] as String?,
    );
  }

  Map<String, dynamic> toMap() {
    return {
      'id': id,
      'subject_id': subjectId,
      'chapter_id': chapterId,
      'question': question,
      'option_a': options[0],
      'option_b': options[1],
      'option_c': options[2],
      'option_d': options[3],
      'correct_answer_index': correctAnswerIndex,
      'explanation': explanation,
      'image_path': imagePath,
      'exam_year': examYear,
      'exam_name': examName,
    };
  }
}