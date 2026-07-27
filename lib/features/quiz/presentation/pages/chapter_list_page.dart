import 'package:flutter/material.dart';
import 'package:bpsc_prep/features/home/domain/models/subject.dart';
import 'package:bpsc_prep/features/quiz/data/repositories/chapter_repository_impl.dart';
import 'package:bpsc_prep/features/quiz/presentation/widgets/chapter_card.dart';
import 'package:go_router/go_router.dart';

class ChapterListPage extends StatelessWidget {
  final Subject subject;

  const ChapterListPage({
    super.key,
    required this.subject,
  });

  @override
  Widget build(BuildContext context) {
    final repository = ChapterRepositoryImpl();
    final chapters = repository.getChaptersBySubject(subject.id);

    return Scaffold(
      appBar: AppBar(
        title: Text(subject.name),
      ),
      body: ListView.builder(
        padding: const EdgeInsets.all(16),
        itemCount: chapters.length,
        itemBuilder: (context, index) {
          final chapter = chapters[index];

         return ChapterCard(
            chapter: chapter,
            onTap: () {
                context.push(
                '/study-mode',
                extra: chapter,
                );
             },
          );
        },
      ),
    );
  }
}