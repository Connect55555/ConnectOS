// ConnectOS dock: a floating glass dock at the bottom of the primary monitor
// with favourite and running applications and an "show applications" button.
// SPDX-License-Identifier: GPL-3.0-or-later

import Clutter from 'gi://Clutter';
import GLib from 'gi://GLib';
import Shell from 'gi://Shell';
import St from 'gi://St';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import * as AppFavorites from 'resource:///org/gnome/shell/ui/appFavorites.js';

const MARGIN = 10;

export class Dock {
    constructor(settings) {
        this._settings = settings;
        this._appSystem = Shell.AppSystem.get_default();
        this._signals = [];

        this.container = new St.BoxLayout({
            name: 'connectos-dock',
            style_class: 'connectos-dock',
            reactive: true,
            track_hover: true,
        });
        this._box = new St.BoxLayout({style_class: 'connectos-dock-items'});
        this.container.add_child(this._box);

        Main.layoutManager.addChrome(this.container, {trackFullscreen: true});
        // GNOME keeps windows away only from things at the very edge of the screen, and
        // the dock floats above it: an empty strip at the edge reserves the space.
        this._strip = new St.Widget({name: 'connectos-dock-space', reactive: false});
        Main.layoutManager.addChrome(this._strip, {
            affectsInputRegion: false,
            affectsStruts: !settings.get_boolean('dock-autohide'),
        });

        this._connect(this._appSystem, 'installed-changed', () => this._rebuild());
        this._connect(this._appSystem, 'app-state-changed', () => this._rebuild());
        this._connect(AppFavorites.getAppFavorites(), 'changed', () => this._rebuild());
        this._connect(Main.layoutManager, 'monitors-changed', () => this._place());
        this._connect(settings, 'changed::dock-icon-size', () => this._rebuild());
        this._connect(Main.overview, 'showing', () => this.container.hide());
        this._connect(Main.overview, 'hidden', () => {      // no longer "visible" by now
            this.container.show();
            this._place();      // a hidden dock has no size to place it by
        });

        // GNOME shows its chrome again when a window opens, also during the overview.
        this.container.connect('notify::visible', () => {
            if (this.container.visible && Main.overview.visible)
                this.container.hide();
        });

        // The session starts in the overview, which has its own dash.
        if (Main.overview.visible)
            this.container.hide();

        this._rebuild();
    }

    _connect(obj, sig, fn) {
        this._signals.push([obj, obj.connect(sig, fn)]);
    }

    _iconSize() {
        return this._settings.get_int('dock-icon-size');
    }

    _apps() {
        const favs = AppFavorites.getAppFavorites().getFavorites();
        const running = this._appSystem.get_running()
            .filter(a => !favs.includes(a));
        return {favs, running};
    }

    _button(app) {
        const size = this._iconSize();
        const btn = new St.Button({
            style_class: 'app-well-app',
            reactive: true,
            can_focus: true,
            track_hover: true,
            accessible_name: app.get_name(),
        });
        const col = new St.BoxLayout({
            orientation: Clutter.Orientation.VERTICAL,
            x_align: Clutter.ActorAlign.CENTER,
        });
        col.add_child(app.create_icon_texture(size));
        const dot = new St.Widget({
            style_class: 'app-running-dot',
            x_align: Clutter.ActorAlign.CENTER,
            opacity: app.state === Shell.AppState.RUNNING ? 255 : 0,
        });
        col.add_child(dot);
        btn.set_child(col);
        btn.connect('clicked', () => {
            if (app.state === Shell.AppState.RUNNING) {
                const wins = app.get_windows();
                if (wins.length > 0) {
                    Main.activateWindow(wins[0]);
                    return;
                }
            }
            app.open_new_window(-1);
        });
        return btn;
    }

    _rebuild() {
        this._box.destroy_all_children();
        const {favs, running} = this._apps();
        for (const app of favs)
            this._box.add_child(this._button(app));
        if (running.length > 0) {
            this._box.add_child(new St.Widget({
                style_class: 'connectos-dock-separator',
                style: 'width: 1px; margin: 8px 6px; background-color: rgba(255,255,255,0.25);',
            }));
            for (const app of running)
                this._box.add_child(this._button(app));
        }
        const show = new St.Button({
            style_class: 'show-apps',
            accessible_name: 'Show Applications',
            child: new St.Icon({icon_name: 'view-app-grid-symbolic', icon_size: Math.round(this._iconSize() * 0.6)}),
        });
        show.connect('clicked', () => Main.overview.showApps());
        this._box.add_child(show);
        // place once allocation is known
        if (this._idle)
            return;
        this._idle = GLib.idle_add(GLib.PRIORITY_DEFAULT_IDLE, () => {
            this._idle = 0;
            this._place();
            return GLib.SOURCE_REMOVE;
        });
    }

    _place() {
        const mon = Main.layoutManager.primaryMonitor;
        if (!mon || !this.container.get_stage())
            return;
        this.container.set_size(-1, -1);    // forget the last fixed size
        const [, natW] = this.container.get_preferred_width(-1);
        const [, natH] = this.container.get_preferred_height(natW);
        this.container.set_size(natW, natH);
        this.container.set_position(
            Math.round(mon.x + (mon.width - natW) / 2),
            Math.round(mon.y + mon.height - natH - MARGIN));
        if (natH > this._iconSize()) {
            const height = Math.round(natH + 2 * MARGIN);
            this._strip.set_position(mon.x, mon.y + mon.height - height);
            this._strip.set_size(mon.width, height);
        }
    }

    destroy() {
        if (this._idle)
            GLib.source_remove(this._idle);
        this._idle = 0;
        for (const [obj, id] of this._signals)
            obj.disconnect(id);
        this._signals = [];
        Main.layoutManager.removeChrome(this.container);
        this.container.destroy();
        Main.layoutManager.removeChrome(this._strip);
        this._strip.destroy();
    }
}
