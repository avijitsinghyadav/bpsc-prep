import 'package:flutter/material.dart';
import 'package:bpsc_prep/features/home/domain/models/subject.dart';
import '../widgets/practice_option_tile.dart';
import 'package:go_router/go_router.dart';


class SubjectDetailsPage extends StatelessWidget {
  final Subject subject;

  const SubjectDetailsPage({
    super.key,
    required this.subject,
  });

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: Text(subject.name),
      ),
      body: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const Text(
              'Choose how you want to practice',
              style: TextStyle(
                fontSize: 22,
                fontWeight: FontWeight.bold,
              ),
            ),

            const SizedBox(height: 24),

            PracticeOptionTile(
              icon: Icons.menu_book,
              title: 'Practice by Chapter',
              subtitle: 'Practice chapter-wise questions',
              onTap: () {context.push( '/chapters',
                      extra: subject,
                      );
                },
            ),

            PracticeOptionTile(
              icon: Icons.calendar_month,
              title: 'Previous Year Questions',
              subtitle: 'Practice exam-wise questions',
              onTap: () {},
            ),

            PracticeOptionTile(
              icon: Icons.shuffle,
              title: 'Mixed Practice',
              subtitle: 'Random questions from all chapters',
              onTap: () {},
            ),

            PracticeOptionTile(
              icon: Icons.bookmark,
              title: 'Bookmarked Questions',
              subtitle: 'Revise your saved questions',
              onTap: () {},
            ),

            PracticeOptionTile(
              icon: Icons.local_fire_department,
              title: 'Weak Questions',
              subtitle: 'Focus on your weak areas',
              onTap: () {},
            ),
          ],
        ),
      ),
    );
  }
}
