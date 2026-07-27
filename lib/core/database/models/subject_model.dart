import '../database_constants.dart';

class SubjectModel {
  final int id;
  final String name;
  final String icon;
  final int displayOrder;
  final int questionCount;

  const SubjectModel({
    required this.id,
    required this.name,
    required this.icon,
    required this.displayOrder,
    required this.questionCount,
  });

  factory SubjectModel.fromMap(Map<String, dynamic> map) {
    return SubjectModel(
      id: map[DatabaseConstants.id] as int,
      name: map[DatabaseConstants.subjectName] as String,
      icon: map[DatabaseConstants.icon] as String,
      displayOrder: map[DatabaseConstants.displayOrder] as int,
      questionCount: map[DatabaseConstants.questionCount] as int,
    );
  }

  Map<String, dynamic> toMap() {
    return {
      DatabaseConstants.id: id,
      DatabaseConstants.subjectName: name,
      DatabaseConstants.icon: icon,
      DatabaseConstants.displayOrder: displayOrder,
      DatabaseConstants.questionCount: questionCount,
    };
  }

  SubjectModel copyWith({
    int? id,
    String? name,
    String? icon,
    int? displayOrder,
    int? questionCount,
  }) {
    return SubjectModel(
      id: id ?? this.id,
      name: name ?? this.name,
      icon: icon ?? this.icon,
      displayOrder: displayOrder ?? this.displayOrder,
      questionCount: questionCount ?? this.questionCount,
    );
  }

  @override
  String toString() {
    return 'SubjectModel(id: $id, name: $name, icon: $icon, displayOrder: $displayOrder, questionCount: $questionCount)';
  }

  @override
  bool operator ==(Object other) =>
      identical(this, other) ||
      other is SubjectModel &&
          runtimeType == other.runtimeType &&
          id == other.id &&
          name == other.name &&
          icon == other.icon &&
          displayOrder == other.displayOrder &&
          questionCount == other.questionCount;

  @override
  int get hashCode => Object.hash(
        id,
        name,
        icon,
        displayOrder,
        questionCount,
      );
}