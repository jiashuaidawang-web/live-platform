import 'package:flutter_test/flutter_test.dart';
import 'package:live_app/main.dart';

void main() {
  testWidgets('offline state', (tester) async {
    await tester.pumpWidget(const LiveApp());
    expect(find.textContaining('直播广场'), findsOneWidget);
  });
}
