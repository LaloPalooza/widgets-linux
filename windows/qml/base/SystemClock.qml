import QtQml

QtObject {
    id: raiz
    enum E { Hours = 1, Minutes = 2, Seconds = 3 }
    property int precision: SystemClock.Seconds
    property bool enabled: true
    property date date: new Date()
    readonly property int hours: date.getHours()
    readonly property int minutes: date.getMinutes()
    readonly property int seconds: date.getSeconds()
    property Timer _t: Timer {
        running: raiz.enabled
        repeat: true
        triggeredOnStart: true
        interval: 200
        onTriggered: {
            raiz.date = new Date()
            const ms = raiz.date.getMilliseconds(), s = raiz.date.getSeconds()
            interval = raiz.precision === SystemClock.Seconds ? 1005 - ms : (60 - s) * 1000 + 5 - ms
        }
    }
}
