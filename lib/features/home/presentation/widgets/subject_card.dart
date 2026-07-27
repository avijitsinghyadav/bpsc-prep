import 'package:flutter/material.dart';

import '../../domain/models/subject.dart';

class SubjectCard extends StatelessWidget {
  final Subject subject;
  final VoidCallback? onTap;

  const SubjectCard({
    super.key,
    required this.subject,
    this.onTap,
  });

  @override
  Widget build(BuildContext context) {
    return Card(
      elevation: 2,
      clipBehavior: Clip.antiAlias,
      child: InkWell(
        onTap: onTap,
        child: Padding(
          padding: const EdgeInsets.all(16),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
               subject.icon,
               style: const TextStyle(fontSize: 34),
              ),

              const SizedBox(height: 12),

              Text(
                subject.name,
                style: Theme.of(context).textTheme.titleMedium,
              ),

              const SizedBox(height: 8),

              Text(
                '${subject.questionCount} Questions',
                style: Theme.of(context).textTheme.bodySmall,
              ),

              const Spacer(),

            //   LinearProgressIndicator(
            //     value: subject.progress,
            //   ),

              const SizedBox(height: 6),

              // Text(
              //   '${(subject.progress * 100).toInt()}% Completed',
              //   style: Theme.of(context).textTheme.labelSmall,
              // ),
            ],
          ),
        ),
      ),
    );
  }
}