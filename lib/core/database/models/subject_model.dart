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
  bool operator ==(Object other) =>
      identical(this, other) ||
      other is SubjectModel &&
          id == other.id &&
          name == other.name &&
          icon == other.icon &&
          displayOrder == other.displayOrder &&
          questionCount == other.questionCount;

  @override
  int get hashCode =>
      Object.hash(id, name, icon, displayOrder, questionCount);
}