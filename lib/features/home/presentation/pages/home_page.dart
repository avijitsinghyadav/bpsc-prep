import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../subject/presentation/providers/subject_provider.dart';
import '../widgets/subject_card.dart';

class HomePage extends ConsumerWidget {
  const HomePage({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final subjectsAsync = ref.watch(subjectsProvider);

    return Scaffold(
      appBar: AppBar(
        title: const Text('BPSC Prep'),
        centerTitle: true,
      ),
      body: subjectsAsync.when(
        loading: () => const Center(
          child: CircularProgressIndicator(),
        ),
        error: (error, stackTrace) => Center(
          child: Text(error.toString()),
        ),
        data: (subjects) {
          debugPrint("================================");
          debugPrint("SUBJECT COUNT = ${subjects.length}");
          debugPrint("================================");

          if (subjects.isEmpty) {
            return const Center(
              child: Text(
                "No subjects found",
                style: TextStyle(
                  fontSize: 22,
                  fontWeight: FontWeight.bold,
                ),
              ),
            );
          }

          return Padding(
            padding: const EdgeInsets.all(16),
            child: GridView.builder(
              itemCount: subjects.length,
              gridDelegate:
                  const SliverGridDelegateWithFixedCrossAxisCount(
                crossAxisCount: 2,
                crossAxisSpacing: 16,
                mainAxisSpacing: 16,
                childAspectRatio: 0.8,
              ),
              itemBuilder: (context, index) {
                final subject = subjects[index];

                return SubjectCard(
                  subject: subject,
                  onTap: () {
                    context.push(
                      '/subject',
                      extra: subject,
                    );
                  },
                );
              },
            ),
          );
},
      ),
    );
  }
}