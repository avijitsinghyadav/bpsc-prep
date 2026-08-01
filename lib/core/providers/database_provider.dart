import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../database/app_database.dart';

final appDatabaseProvider = Provider<AppDatabase>((ref) {
  // --- TEMPORARY DIAGNOSTIC INSTRUMENTATION (regression investigation) ---
  // Answers item 7: this provider builder should run exactly ONCE per app
  // session -- every consumer (HomePage's subjectsProvider chain, the quiz
  // feature's questionLocalDataSourceProvider chain) calls
  // `ref.watch(appDatabaseProvider)`, and Riverpod caches a plain
  // `Provider`'s value after the first build. If this print appears more
  // than once, something is forcing this provider to rebuild (e.g. a
  // ProviderScope reset) and different consumers could be seeing different
  // AppDatabase instances / SQLite connections.
  print("[DB PROVIDER] appDatabaseProvider building a new AppDatabase "
      "at ${DateTime.now()}");

  final database = AppDatabase();

  ref.onDispose(() {
    print("[DB PROVIDER] appDatabaseProvider disposed "
        "(instance=${identityHashCode(database)}) at ${DateTime.now()}");
    database.close();
  });

  return database;
});