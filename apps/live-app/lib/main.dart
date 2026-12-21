import 'package:flutter/material.dart';

void main() => runApp(const LiveApp());

class LiveApp extends StatelessWidget {
  const LiveApp({super.key});
  @override
  Widget build(BuildContext context) => const MaterialApp(
    home: Scaffold(body: Center(child: Text('直播广场 · 尚未接入媒体服务'))),
  );
}
