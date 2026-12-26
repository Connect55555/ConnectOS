// ConnectOS default Plasma layout: one floating, centred glass panel at the
// bottom with launcher, pinned/running apps, system tray (quick settings) and clock.
var panel = new Panel;
panel.location = "bottom";
panel.height = 2 * Math.floor(gridUnit * 2.6 / 2);
panel.floating = true;
panel.lengthMode = "fit";          // hug its contents, centred like a dock
panel.alignment = "center";
panel.hiding = "dodgewindows";

var launcher = panel.addWidget("org.kde.plasma.kickoff");
launcher.currentConfigGroup = ["General"];
launcher.writeConfig("icon", "connectos-logo");
launcher.writeConfig("favorites", [
    "org.kde.dolphin.desktop",
    "connectos-browser.desktop",
    "org.connectos.Software.desktop",
    "vlc.desktop",
    "org.kde.kate.desktop",
    "org.kde.konsole.desktop",
    "org.kde.gwenview.desktop",
    "org.kde.okular.desktop",
    "systemsettings.desktop"
]);

var tasks = panel.addWidget("org.kde.plasma.icontasks");
tasks.currentConfigGroup = ["General"];
tasks.writeConfig("launchers", [
    "applications:org.kde.dolphin.desktop",
    "applications:connectos-browser.desktop",
    "applications:org.connectos.Software.desktop",
    "applications:org.kde.konsole.desktop",
    "applications:systemsettings.desktop"
]);
tasks.writeConfig("iconSpacing", 2);

panel.addWidget("org.kde.plasma.marginsseparator");
panel.addWidget("org.kde.plasma.systemtray");

var clock = panel.addWidget("org.kde.plasma.digitalclock");
clock.currentConfigGroup = ["Appearance"];
clock.writeConfig("showDate", true);
clock.writeConfig("dateFormat", "shortDate");

var desktopsArray = desktopsForActivity(currentActivity());
for (var j = 0; j < desktopsArray.length; j++) {
    desktopsArray[j].wallpaperPlugin = "org.kde.image";
    desktopsArray[j].currentConfigGroup = ["Wallpaper", "org.kde.image", "General"];
    desktopsArray[j].writeConfig("Image", "file:///usr/share/wallpapers/ConnectOS-Aurora/");
}
