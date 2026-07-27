import 'package:flutter/material.dart';

class PracticeCompletedPage extends StatefulWidget {
  final String chapterName;
  final int totalQuestions;

  const PracticeCompletedPage({
    super.key,
    required this.chapterName,
    required this.totalQuestions,
  });

  @override
  State<PracticeCompletedPage> createState() =>
      _PracticeCompletedPageState();
}

class _PracticeCompletedPageState extends State<PracticeCompletedPage>
    with SingleTickerProviderStateMixin {
  late AnimationController _controller;
  late Animation<double> _scaleAnimation;
  late Animation<double> _fadeAnimation;

  @override
  void initState() {
    super.initState();

    _controller = AnimationController(
      vsync: this,
      duration: const Duration(milliseconds: 900),
    );

    _scaleAnimation = Tween<double>(
      begin: 0,
      end: 1,
    ).animate(
      CurvedAnimation(
        parent: _controller,
        curve: Curves.elasticOut,
      ),
    );

    _fadeAnimation = Tween<double>(
      begin: 0,
      end: 1,
    ).animate(
      CurvedAnimation(
        parent: _controller,
        curve: Curves.easeIn,
      ),
    );

    _controller.forward();
  }

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    String motivationMessage;
    String emoji;
    Color messageColor;

    if (widget.totalQuestions < 10) {
      emoji = "🌱";
      motivationMessage = "Great start! Keep practicing.";
      messageColor = Colors.green;
    } else if (widget.totalQuestions <= 50) {
      emoji = "💪";
      motivationMessage = "Nice work! You're building consistency.";
      messageColor = Colors.blue;
    } else {
      emoji = "🏆";
      motivationMessage =
          "Excellent dedication! You're mastering this chapter.";
      messageColor = Colors.orange;
    }

    return Scaffold(
      appBar: AppBar(
        title: const Text("Practice Completed"),
      ),
      body: SafeArea(
        child: SingleChildScrollView(
            padding: const EdgeInsets.all(24),
            child: FadeTransition(
            opacity: _fadeAnimation,
            child: ConstrainedBox(
                constraints: BoxConstraints(
                minHeight: MediaQuery.of(context).size.height -
                    kToolbarHeight -
                    MediaQuery.of(context).padding.top -
                    48,
                ),
        child: IntrinsicHeight(
          child: Column(
              children: [
                const SizedBox(height: 20),

                ScaleTransition(
                  scale: _scaleAnimation,
                  child: const Icon(
                    Icons.emoji_events_rounded,
                    color: Colors.amber,
                    size: 95,
                  ),
                ),

                const SizedBox(height: 20),

                const Text(
                  "🎉 Congratulations!",
                  style: TextStyle(
                    fontSize: 30,
                    fontWeight: FontWeight.bold,
                  ),
                ),

                const SizedBox(height: 8),

                Text(
                  widget.chapterName,
                  textAlign: TextAlign.center,
                  style: const TextStyle(
                    fontSize: 24,
                    fontWeight: FontWeight.w600,
                  ),
                ),

                const SizedBox(height: 30),

                Card(
                  elevation: 6,
                  shape: RoundedRectangleBorder(
                    borderRadius: BorderRadius.circular(20),
                  ),
                  child: Padding(
                    padding: const EdgeInsets.symmetric(
                      vertical: 24,
                      horizontal: 20,
                    ),
                    child: Column(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        const Text(
                          "Questions Practiced",
                          style: TextStyle(
                            fontSize: 20,
                          ),
                        ),
                        const SizedBox(height: 12),
                        Text(
                          "${widget.totalQuestions}",
                          style: const TextStyle(
                            fontSize: 50,
                            fontWeight: FontWeight.bold,
                          ),
                        ),
                      ],
                    ),
                  ),
                ),

                const SizedBox(height: 30),

                Text(
                  emoji,
                  style: const TextStyle(fontSize: 48),
                ),

                const SizedBox(height: 10),

                Text(
                  motivationMessage,
                  textAlign: TextAlign.center,
                  style: TextStyle(
                    fontSize: 20,
                    fontWeight: FontWeight.bold,
                    color: messageColor,
                  ),
                ),

                const SizedBox(height: 12),

                const Text(
                  "You're one step closer to cracking BPSC.\nKeep your streak alive and practice daily!",
                  textAlign: TextAlign.center,
                  style: TextStyle(
                    fontSize: 16,
                    color: Colors.grey,
                  ),
                ),

                const SizedBox(height: 24),

                SizedBox(
                  width: double.infinity,
                  child: ElevatedButton.icon(
                    icon: const Icon(Icons.refresh),
                    label: const Text(
                      "Practice Again",
                      style: TextStyle(fontSize: 16),
                    ),
                    onPressed: () {
                      Navigator.pop(context);
                    },
                  ),
                ),

                const SizedBox(height: 12),

                SizedBox(
                  width: double.infinity,
                  child: OutlinedButton.icon(
                    icon: const Icon(Icons.home),
                    label: const Text(
                      "Back to Home",
                      style: TextStyle(fontSize: 16),
                    ),
                    onPressed: () {
                      Navigator.popUntil(
                        context,
                        (route) => route.isFirst,
                      );
                    },
                  ),
                ),
              ],
            ),
          ),
        ),
      ),
      ),
     ),
    );
  }
}