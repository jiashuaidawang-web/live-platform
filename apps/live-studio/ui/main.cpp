#include <QApplication>
#include <QLabel>
int main(int argc, char** argv) {
    QApplication app(argc, argv);
    QLabel label("Live Studio  |  Offline");
    label.resize(640, 360);
    label.show();
    return app.exec();
}
