import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../../core/database/models/subject_model.dart';
import '../../data/repositories/subject_repository_impl.dart';
import '../../domain/repositories/subject_repository.dart';
import '../../../../core/providers/database_provider.dart';

final subjectRepositoryProvider = Provider<SubjectRepository>((ref) {
  final database = ref.watch(appDatabaseProvider);

  return SubjectRepositoryImpl(database);
});

final subjectsProvider = FutureProvider<List<SubjectModel>>((ref) async {
  final repository = ref.watch(subjectRepositoryProvider);
  return repository.getAllSubjects();
});