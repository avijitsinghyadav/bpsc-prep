class DatabaseConstants {
  DatabaseConstants._();

  static const String databaseName = 'bpsc_prep.db';
  static const int databaseVersion = 1;

  // Tables
  static const String questionsTable = 'questions';
  static const String subjectsTable = 'subjects';
  static const String chaptersTable = 'chapters';
  static const String userProgressTable = 'user_progress';

  // Questions
  static const String id = 'id';
  static const String subjectId = 'subject_id';
  static const String chapterId = 'chapter_id';

  static const String question = 'question';

  static const String optionA = 'option_a';
  static const String optionB = 'option_b';
  static const String optionC = 'option_c';
  static const String optionD = 'option_d';

  static const String correctAnswerIndex = 'correct_answer_index';

  static const String explanation = 'explanation';

  static const String imagePath = 'image_path';

  static const String examYear = 'exam_year';

  static const String examName = 'exam_name';

  // Subjects
  static const String subjectName = 'name';

  // Chapters
  static const String chapterName = 'name';

  // User Progress
  static const String selectedOption = 'selected_option';
  static const String bookmarked = 'bookmarked';
  static const String lastAttempted = 'last_attempted';
  static const String attempts = 'attempts';
  static const String correctAttempts = 'correct_attempts';
}