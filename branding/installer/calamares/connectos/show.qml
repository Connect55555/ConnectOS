// ConnectOS installer slideshow (Calamares slideshow API 2).
import QtQuick
import calamares.slideshow 1.0

Presentation {
    id: presentation

    function nextSlide() { presentation.goToNextSlide() }

    Timer {
        id: advance
        interval: 9000
        running: presentation.activatedInCalamares
        repeat: true
        onTriggered: nextSlide()
    }

    // One picture behind all slides: a slide itself leaves a margin around it.
    Image {
        anchors.fill: parent
        z: -1
        source: "wallpaper.png"
        fillMode: Image.PreserveAspectCrop
    }

    component GlassSlide: Slide {
        property string heading
        property string body
        Rectangle {
            anchors.centerIn: parent
            width: parent.width * 0.72; height: col.implicitHeight + 60
            radius: 22
            color: Qt.rgba(0.086, 0.106, 0.141, 0.66)
            border.color: Qt.rgba(1, 1, 1, 0.14)
            Column {
                id: col
                anchors.centerIn: parent
                width: parent.width - 60
                spacing: 12
                Text { text: heading; color: "#EEF2F8"; font.pixelSize: 26; font.weight: Font.DemiBold
                       font.family: "Inter"; width: parent.width; wrapMode: Text.WordWrap }
                Text { text: body; color: "#C9D3E3"; font.pixelSize: 15; font.family: "Inter"
                       width: parent.width; wrapMode: Text.WordWrap; lineHeight: 1.25 }
            }
        }
    }

    GlassSlide {
        heading: "Welcome to ConnectOS"
        body: "An independent Linux system built from source, with one design language across KDE Plasma and GNOME."
    }
    GlassSlide {
        heading: "ConnectOS Glass"
        body: "Translucent, background-aware surfaces. Choose Clear, Frosted or Solid at any time with connectos-appearance — Solid keeps everything opaque for readability and speed."
    }
    GlassSlide {
        heading: "More programs, one click away"
        body: "Open Software to find, install and remove programs. Every package is signed and checked before it is installed."
    }
    GlassSlide {
        heading: "When it is done"
        body: "Restart, take out the ConnectOS disc or USB stick, and sign in with the account you just created."
    }

    function onActivate() { presentation.currentSlide = 0 }
    function onLeave() { }
}
