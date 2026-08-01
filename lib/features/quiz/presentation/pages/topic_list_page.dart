import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../domain/models/chapter.dart';
import '../providers/quiz_providers.dart';
import '../widgets/topic_card.dart';

class TopicListPage extends ConsumerWidget {
  final Chapter chapter;

  const TopicListPage({
    super.key,
    required this.chapter,
  });

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final topicsAsync = ref.watch(topicsProvider(chapter.id));

    return Scaffold(
      appBar: AppBar(
        title: Text(chapter.name),
      ),
      body: topicsAsync.when(
        loading: () => const Center(
          child: CircularProgressIndicator(),
        ),
        error: (error, stackTrace) => Center(
          child: Text(error.toString()),
        ),
        data: (topics) {
          if (topics.isEmpty) {
            return const Center(
              child: Text(
                'No Topics Found',
                style: TextStyle(fontSize: 18),
              ),
            );
          }

          return ListView.builder(
            padding: const EdgeInsets.all(16),
            itemCount: topics.length,
            itemBuilder: (context, index) {
              final topic = topics[index];

              return TopicCard(
                topic: topic,
                onTap: () {
                  context.push(
                    '/study-mode',
                    extra: {
                      'chapter': chapter,
                      'topic': topic.name,
                    },
                  );
                },
              );
            },
          );
        },
      ),
    );
  }
}
