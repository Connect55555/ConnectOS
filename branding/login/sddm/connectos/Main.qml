// ConnectOS SDDM login theme (Qt 6). Glass card over a blurred Aurora wallpaper.
// Uses only the SDDM greeter API: sddm, userModel, sessionModel, config.
// SPDX-License-Identifier: GPL-3.0-or-later
import QtQuick
import QtQuick.Controls
import QtQuick.Effects
import QtQuick.Layouts

Item {
    id: root
    width: 1920; height: 1080

    readonly property color textColor: "#EEF2F8"
    readonly property color subColor: "#A3ADBD"
    readonly property color accent: "#3D8BFF"
    property int sessionIndex: sessionModel.lastIndex >= 0 ? sessionModel.lastIndex : 0
    property string userName: userModel.lastUser

    // Qt's own look for these is plain white, so they get the glass one here.
    component GlassSurface: Rectangle {
        property bool strong: false
        radius: 12
        color: Qt.rgba(1, 1, 1, strong ? 0.16 : 0.08)
        border.color: Qt.rgba(1, 1, 1, 0.18)
        border.width: 1
    }
    component GlassButton: Button {
        id: glassButton
        leftPadding: 18; rightPadding: 18; topPadding: 10; bottomPadding: 10
        font { family: "Inter"; pixelSize: 14 }
        contentItem: Text {
            text: glassButton.text; font: glassButton.font; color: root.textColor
            horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter
        }
        background: GlassSurface {
            strong: glassButton.hovered || glassButton.down
            border.color: glassButton.visualFocus ? root.accent : Qt.rgba(1, 1, 1, 0.18)
        }
    }
    component GlassComboBox: ComboBox {
        id: combo
        leftPadding: 14; rightPadding: 34; topPadding: 10; bottomPadding: 10
        font { family: "Inter"; pixelSize: 15 }
        contentItem: Text {
            text: combo.displayText; font: combo.font; color: root.textColor
            elide: Text.ElideRight; verticalAlignment: Text.AlignVCenter
        }
        indicator: Text {
            x: combo.width - width - 14
            anchors.verticalCenter: parent.verticalCenter
            text: "\u25BE"; color: root.subColor; font.pixelSize: 15
        }
        background: GlassSurface {
            strong: combo.hovered || combo.down
            border.color: combo.visualFocus ? root.accent : Qt.rgba(1, 1, 1, 0.18)
        }
        delegate: ItemDelegate {
            id: entry
            required property int index
            width: ListView.view ? ListView.view.width : 0
            highlighted: combo.highlightedIndex === index
            contentItem: Text {
                text: combo.textAt(entry.index); font: combo.font; color: root.textColor
                elide: Text.ElideRight; verticalAlignment: Text.AlignVCenter
            }
            background: Rectangle { radius: 8; color: entry.highlighted ? root.accent : "transparent" }
        }
        popup: Popup {
            // Upwards where there is no room below.
            y: combo.mapToItem(root, 0, 0).y > root.height * 0.75 ? -height - 6 : combo.height + 6
            width: combo.width
            padding: 6
            implicitHeight: Math.min(contentItem.implicitHeight + 12, 320)
            contentItem: ListView {
                clip: true
                implicitHeight: contentHeight
                model: combo.popup.visible ? combo.delegateModel : null
                currentIndex: combo.highlightedIndex
            }
            background: Rectangle {
                radius: 14; color: "#F01A1F28"
                border.color: Qt.rgba(1, 1, 1, 0.18); border.width: 1
            }
        }
    }

    Image {
        id: wallpaper
        anchors.fill: parent
        source: config.background || "background.png"
        fillMode: Image.PreserveAspectCrop
    }
    MultiEffect {
        anchors.fill: wallpaper
        source: wallpaper
        blurEnabled: true
        blurMax: 64
        blur: 0.55
        brightness: -0.08
    }

    // clock
    Column {
        anchors.horizontalCenter: parent.horizontalCenter
        y: parent.height * 0.12
        spacing: 4
        Text {
            id: clock
            anchors.horizontalCenter: parent.horizontalCenter
            color: root.textColor
            font { family: "Inter"; pixelSize: 84; weight: Font.Light }
            text: Qt.formatTime(new Date(), "hh:mm")
        }
        Text {
            id: date
            anchors.horizontalCenter: parent.horizontalCenter
            color: root.subColor
            font { family: "Inter"; pixelSize: 20 }
            text: Qt.formatDate(new Date(), "dddd, d MMMM")
        }
        Timer {
            interval: 1000; running: true; repeat: true
            onTriggered: { clock.text = Qt.formatTime(new Date(), "hh:mm"); date.text = Qt.formatDate(new Date(), "dddd, d MMMM") }
        }
    }

    // glass card
    Rectangle {
        id: card
        width: 380; height: column.implicitHeight + 56
        anchors.centerIn: parent
        anchors.verticalCenterOffset: 60
        radius: 22
        color: Qt.rgba(0.086, 0.106, 0.141, 0.62)
        border.color: Qt.rgba(1, 1, 1, 0.14)
        border.width: 1
        Rectangle {   // top reflection
            anchors { left: parent.left; right: parent.right; top: parent.top; margins: 1 }
            height: parent.height * 0.45; radius: parent.radius
            gradient: Gradient {
                GradientStop { position: 0; color: Qt.rgba(1, 1, 1, 0.10) }
                GradientStop { position: 1; color: Qt.rgba(1, 1, 1, 0) }
            }
        }

        ColumnLayout {
            id: column
            anchors { left: parent.left; right: parent.right; top: parent.top; margins: 28 }
            spacing: 14

            Image {
                Layout.alignment: Qt.AlignHCenter
                source: "logo.png"
                sourceSize: Qt.size(72, 72)
            }
            GlassComboBox {
                id: userBox
                Layout.fillWidth: true
                model: userModel
                textRole: "name"
                currentIndex: Math.max(0, userModel.lastIndex)
                onCurrentIndexChanged: root.userName = userModel.data(userModel.index(currentIndex, 0), Qt.UserRole + 1)
            }
            TextField {
                id: password
                Layout.fillWidth: true
                echoMode: TextInput.Password
                placeholderText: "Password"
                placeholderTextColor: root.subColor
                leftPadding: 14; rightPadding: 14; topPadding: 10; bottomPadding: 10
                focus: true
                font { family: "Inter"; pixelSize: 15 }
                color: root.textColor
                background: Rectangle {
                    radius: 12
                    color: Qt.rgba(1, 1, 1, 0.08)
                    border.color: password.activeFocus ? root.accent : Qt.rgba(1, 1, 1, 0.18)
                    border.width: password.activeFocus ? 2 : 1
                }
                onAccepted: sddm.login(root.userName, password.text, root.sessionIndex)
            }
            Button {
                Layout.fillWidth: true
                topPadding: 10; bottomPadding: 10
                text: "Sign In"
                font { family: "Inter"; pixelSize: 15; weight: Font.DemiBold }
                contentItem: Text {
                    text: parent.text; font: parent.font; color: "white"
                    horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter
                }
                background: Rectangle { radius: 12; color: parent.down ? "#2F74E0" : root.accent }
                onClicked: sddm.login(root.userName, password.text, root.sessionIndex)
            }
            Text {
                id: message
                Layout.fillWidth: true
                horizontalAlignment: Text.AlignHCenter
                color: "#FF8A96"
                font { family: "Inter"; pixelSize: 13 }
                text: ""
            }
        }
    }

    // bottom bar: session + power
    RowLayout {
        anchors { left: parent.left; right: parent.right; bottom: parent.bottom; margins: 24 }
        GlassComboBox {
            font.pixelSize: 14
            model: sessionModel
            textRole: "name"
            currentIndex: root.sessionIndex
            onActivated: root.sessionIndex = currentIndex
            Layout.preferredWidth: 240
        }
        Item { Layout.fillWidth: true }
        GlassButton { text: "Restart"; visible: sddm.canReboot; onClicked: sddm.reboot() }
        GlassButton { text: "Shut Down"; visible: sddm.canPowerOff; onClicked: sddm.powerOff() }
    }

    Connections {
        target: sddm
        function onLoginFailed() {
            message.text = "Incorrect password. Try again."
            password.text = ""
            password.forceActiveFocus()
        }
        function onLoginSucceeded() { message.text = "" }
    }
}
