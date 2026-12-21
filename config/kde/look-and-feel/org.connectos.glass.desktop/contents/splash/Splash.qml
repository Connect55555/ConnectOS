// ConnectOS KSplash: logo on the Aurora wallpaper with a glass progress pill.
import QtQuick

Rectangle {
    id: root
    color: "#0A1020"
    property int stage

    onStageChanged: {
        if (stage == 2) intro.running = true
    }

    Image {
        anchors.fill: parent
        source: "images/background.png"
        fillMode: Image.PreserveAspectCrop
    }

    Image {
        id: logo
        width: 128; height: 128
        anchors.centerIn: parent
        anchors.verticalCenterOffset: -24
        source: "images/logo.png"
        sourceSize: Qt.size(256, 256)
        opacity: 0
        scale: 0.92
    }

    Rectangle {
        id: track
        width: 220; height: 6; radius: 3
        anchors.top: logo.bottom
        anchors.topMargin: 36
        anchors.horizontalCenter: parent.horizontalCenter
        color: Qt.rgba(1, 1, 1, 0.16)
        Rectangle {
            height: parent.height; radius: 3
            width: parent.width * Math.min(1, root.stage / 6)
            gradient: Gradient {
                orientation: Gradient.Horizontal
                GradientStop { position: 0; color: "#4F7BFF" }
                GradientStop { position: 1; color: "#38D6C4" }
            }
            Behavior on width { NumberAnimation { duration: 360; easing.type: Easing.OutCubic } }
        }
    }

    ParallelAnimation {
        id: intro
        NumberAnimation { target: logo; property: "opacity"; to: 1; duration: 360; easing.type: Easing.OutCubic }
        NumberAnimation { target: logo; property: "scale"; to: 1; duration: 360; easing.type: Easing.OutCubic }
    }
}
