import 'package:flutter/widgets.dart';

void main() => runApp(const LiveApp());

class LiveApp extends StatelessWidget {
  const LiveApp({super.key});

  @override
  Widget build(BuildContext context) => const Directionality(
        textDirection: TextDirection.ltr,
        child: ColoredBox(
          color: Color(0xFF0A1727),
          child: Center(
            child: Text(
              '直播广场 · 尚未接入媒体服务',
              style: TextStyle(color: Color(0xFFF1F6FA), fontSize: 18),
            ),
          ),
        ),
      );
}
