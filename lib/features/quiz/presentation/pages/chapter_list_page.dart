import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../../core/database/models/subject_model.dart';
import '../../domain/models/chapter.dart';
import '../providers/quiz_providers.dart';
import '../widgets/chapter_card.dart';

class ChapterListPage extends ConsumerWidget {
  final SubjectModel subject;

  const ChapterListPage({
    super.key,
    required this.subject,
  });

  Future<void> _onChapterTap(
    BuildContext context,
    WidgetRef ref,
    Chapter chapter,
  ) async {
    // A chapter only gets a topic list step if it actually has topics --
    // most chapters do, but some rows have an empty `topic` (see the
    // dataset's ~2.5% coverage gap), so this stays conditional rather than
    // always inserting the extra screen.
    final topics = await ref.read(topicsProvider(chapter.id).future);

    if (!context.mounted) return;

    if (topics.isNotEmpty) {
      context.push('/topics', extra: chapter);
    } else {
      context.push(
        '/study-mode',
        extra: {
          'chapter': chapter,
          'topic': null,
        },
      );
    }
  }

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final chaptersAsync = ref.watch(chaptersProvider(subject.id));

    return Scaffold(
      appBar: AppBar(
        title: Text(subject.name),
      ),
      body: chaptersAsync.when(
        loading: () => const Center(
          child: CircularProgressIndicator(),
        ),
        error: (error, stackTrace) => Center(
          child: Text(error.toString()),
        ),
        data: (chapters) {
          if (chapters.isEmpty) {
            return const Center(
              child: Text(
                'No Chapters Found',
                style: TextStyle(fontSize: 18),
              ),
            );
          }

          return ListView.builder(
            padding: const EdgeInsets.all(16),
            itemCount: chapters.length,
            itemBuilder: (context, index) {
              final chapter = chapters[index];

              return ChapterCard(
                chapter: chapter,
                onTap: () => _onChapterTap(context, ref, chapter),
              );
            },
          );
        },
      ),
    );
  }
}
