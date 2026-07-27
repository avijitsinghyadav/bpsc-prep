import 'package:bpsc_prep/features/quiz/domain/models/question.dart';

const List<Question> dummyQuestions = [

  Question(
    id: 1,
    subjectId: 1,
    chapterId: 1,
    question: 'Who founded the Maurya Empire?',
    options: [
      'Ashoka',
      'Chandragupta Maurya',
      'Bindusara',
      'Harsha',
    ],
    correctAnswerIndex: 1,
    explanation:
        'Chandragupta Maurya founded the Maurya Empire around 322 BCE.',
    imagePath: null,
    examYear: 2023,
    examName: 'BPSC 69th PT',
  ),

  Question(
    id: 2,
    subjectId: 1,
    chapterId: 1,
    question: 'Who was the teacher of Chandragupta Maurya?',
    options: [
      'Aryabhata',
      'Chanakya',
      'Kalidasa',
      'Patanjali',
    ],
    correctAnswerIndex: 1,
    explanation:
        'Chanakya (Kautilya) mentored Chandragupta Maurya and helped establish the Mauryan Empire.',
    imagePath: null,
    examYear: null,
    examName: null,
  ),

  Question(
    id: 3,
    subjectId: 1,
    chapterId: 1,
    question: 'Which dynasty ruled before the Mauryas?',
    options: [
      'Nanda Dynasty',
      'Gupta Dynasty',
      'Kushan Dynasty',
      'Satavahana Dynasty',
    ],
    correctAnswerIndex: 0,
    explanation:
        'The Nanda Dynasty ruled Magadha immediately before the Mauryan Empire.',
    imagePath: null,
    examYear: 2021,
    examName: 'BPSC 67th PT',
  ),
];