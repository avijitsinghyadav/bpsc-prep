import 'package:flutter/material.dart';

import '../../data/repositories/home_repository_impl.dart';
import '../widgets/subject_card.dart';
import 'package:go_router/go_router.dart';

class HomePage extends StatelessWidget {
  const HomePage({super.key});

  @override
  Widget build(BuildContext context) {
    // Repository
    final repository = HomeRepositoryImpl();

    // Fetch all subjects
    final subjects = repository.getSubjects();

    return Scaffold(
      appBar: AppBar(
        title: const Text('BPSC Prep'),
        centerTitle: true,
      ),
      body: Padding(
        padding: const EdgeInsets.all(16.0),
        child: GridView.builder(
          itemCount: subjects.length,
          gridDelegate: const SliverGridDelegateWithFixedCrossAxisCount(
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
                context.push('/subject',extra: subject,);
              },
            );
          },
        ),
      ),
    );
  }
}