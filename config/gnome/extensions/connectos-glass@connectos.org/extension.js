// ConnectOS Glass for GNOME Shell.
// Applies the Glass design system to shell surfaces and provides the dock.
// SPDX-License-Identifier: GPL-3.0-or-later

import Shell from 'gi://Shell';
import St from 'gi://St';
import {Extension} from 'resource:///org/gnome/shell/extensions/extension.js';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';

import {Dock} from './dock.js';

// Blur radius and dimming per mode. Kept in sync with branding/glass/tokens.json
// (modes.*.blur_radius_px); 0 disables the blur effect entirely (Solid).
// The blurred area follows the rounded corners of the surface it belongs to
// (config/gnome/patches/gnome-shell-rounded-blur.patch).
const MODES = {
    clear:   {radius: 28, brightness: 1.0},
    frosted: {radius: 56, brightness: 1.0},
    solid:   {radius: 0,  brightness: 1.0},
};
const MODE_NAMES = ['clear', 'frosted', 'solid'];

export default class ConnectOSGlass extends Extension {
    enable() {
        this._settings = this.getSettings();
        this._blurred = [];     // [{actor, effect}]
        this._signals = [];

        Main.layoutManager.uiGroup.add_style_class_name('connectos-glass');
        this._applyMode();
        this._signals.push([this._settings,
            this._settings.connect('changed::appearance-mode', () => this._applyMode())]);

        this._dock = null;
        this._syncDock();
        this._signals.push([this._settings,
            this._settings.connect('changed::dock-enabled', () => this._syncDock())]);

        // Shell surfaces that are created lazily get blurred when they appear.
        this._signals.push([Main.overview,
            Main.overview.connect('showing', () => this._blurOverview(true))]);
        this._signals.push([Main.overview,
            Main.overview.connect('hidden', () => this._blurOverview(false))]);
    }

    disable() {
        for (const [obj, id] of this._signals)
            obj.disconnect(id);
        this._signals = [];
        this._clearBlur();
        this._dock?.destroy();
        this._dock = null;
        const ui = Main.layoutManager.uiGroup;
        ui.remove_style_class_name('connectos-glass');
        for (const m of MODE_NAMES)
            ui.remove_style_class_name(`connectos-glass-${m}`);
        this._settings = null;
    }

    get mode() {
        return this._settings.get_string('appearance-mode');
    }

    _applyMode() {
        const ui = Main.layoutManager.uiGroup;
        for (const m of MODE_NAMES)
            ui.remove_style_class_name(`connectos-glass-${m}`);
        ui.add_style_class_name(`connectos-glass-${this.mode}`);

        this._clearBlur();
        if (MODES[this.mode].radius === 0)
            return;     // Solid: no blur, opaque surfaces from the stylesheet

        this._blur(Main.panel);
        const qs = Main.panel.statusArea.quickSettings;
        if (qs?.menu?.box)
            this._blur(qs.menu.box);
        const dm = Main.panel.statusArea.dateMenu;
        if (dm?.menu?.box)
            this._blur(dm.menu.box);
        if (this._dock)
            this._blur(this._dock.container);
    }

    _blurOverview(on) {
        // Blurs the live workspace behind the overview's search and app grid.
        const view = Main.overview._overview?._controls;
        if (!view)
            return;
        if (on && MODES[this.mode].radius > 0)
            this._blur(view, true);
        else
            this._unblur(view);
    }

    _blur(actor, dim = false) {
        if (!actor || this._blurred.some(b => b.actor === actor))
            return;
        const m = MODES[this.mode];
        const effect = new Shell.BlurEffect({
            radius: m.radius,
            brightness: dim ? m.brightness * 0.8 : m.brightness,
            mode: Shell.BlurMode.BACKGROUND,
        });
        actor.add_effect_with_name('connectos-glass-blur', effect);
        const entry = {actor, effect, styleId: 0};
        if (actor instanceof St.Widget) {
            const follow = () => {
                if (!actor.get_stage())
                    return;
                const node = actor.get_theme_node();
                const top = node.get_border_radius(St.Corner.TOPLEFT);
                const bottom = node.get_border_radius(St.Corner.BOTTOMLEFT);
                effect.corner_radius = bottom;
                effect.square_top = top === 0;
            };
            entry.styleId = actor.connect('style-changed', follow);
            follow();
        }
        this._blurred.push(entry);
    }

    _unblur(actor) {
        this._blurred = this._blurred.filter(b => {
            if (b.actor !== actor)
                return true;
            this._remove(b);
            return false;
        });
    }

    _remove(b) {
        if (b.styleId)
            b.actor.disconnect(b.styleId);
        b.actor.remove_effect(b.effect);
    }

    _clearBlur() {
        for (const b of this._blurred) {
            try {
                this._remove(b);
            } catch (e) {
                // actor already destroyed
            }
        }
        this._blurred = [];
    }

    _syncDock() {
        const want = this._settings.get_boolean('dock-enabled');
        if (want && !this._dock) {
            this._dock = new Dock(this._settings);
            if (MODES[this.mode].radius > 0)
                this._blur(this._dock.container);
        } else if (!want && this._dock) {
            this._unblur(this._dock.container);
            this._dock.destroy();
            this._dock = null;
        }
    }
}
