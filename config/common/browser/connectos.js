// ConnectOS Browser defaults.
// Clear parts of the window by drawing over them instead of with a scissored
// clear. With QEMU's virtual graphics card (virgl) the scissored clear also wiped
// neighbouring parts: pieces of pages and toolbar were blank or stayed behind.
pref("gfx.webrender.scissored-cache-clears.enabled", false);
