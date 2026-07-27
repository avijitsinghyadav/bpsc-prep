import 'package:flutter/material.dart';

import '../../../../core/database/models/subject_model.dart';

class SubjectCard extends StatelessWidget {
  final SubjectModel subject;
  final VoidCallback? onTap;

  const SubjectCard({
    super.key,
    required this.subject,
    this.onTap,
  });

  IconData _getIcon(String iconName) {
    switch (iconName) {
      case 'history':
        return Icons.history_edu;
      case 'public':
        return Icons.public;
      case 'gavel':
        return Icons.gavel;
      case 'account_balance':
        return Icons.account_balance;
      case 'science':
        return Icons.science;
      default:
        return Icons.menu_book;
    }
  }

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
              Icon(
                _getIcon(subject.icon),
                size: 36,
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
            ],
          ),
        ),
      ),
    );
  }
}