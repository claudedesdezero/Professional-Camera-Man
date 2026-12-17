# Camera support — what is real

"Tested" means the author ran it against a physical camera. Everything else is written from public documentation and checked only against simulated cameras (see `tests/`).

| Brand / family | Adapter | Controls | Live view in the app | Status |
|---|---|---|---|---|
| Canon EOS R50 V | `canon_ccapi` | record, zoom, focus/AF, ISO, aperture, shutter, WB/Kelvin, battery, card, mic-dropped, release | ✅ MJPEG from the camera | ✅ tested |
| Other Canon bodies that Canon lists as supporting CCAPI | `canon_ccapi` | same API family; settings that don't exist are simply not shown | ✅ | ⚠️ untested |
| Blackmagic Pocket / URSA | `blackmagic_rest` | record, ISO, WB, shutter, iris, zoom, AF | ❌ (no stream in the REST API → use a video input) | ⚠️ untested |
| GoPro HERO9+ | `gopro_http` | record, battery, card time/space, overheating, resolution + fps (Advanced dialog), digital zoom | ✅ if `ffmpeg` is installed (UDP MPEG-TS → JPEG; verified with a simulated stream). Otherwise use GoPro *Webcam mode* as video input | ⚠️ untested on a real camera |
| Sony, legacy Wi-Fi bodies (a5000/5100/6000, QX, RX100…) | `sony_remote` | record, ISO, shutter, WB, zoom | ✅ (Sony live-view packets) | ⚠️ untested |
| Sony current Alphas (a7 IV, a7S III, FX3/FX30, ZV-E1, a1…) | — | Sony's control interface is the native **Camera Remote SDK**, not an HTTP API | via USB-webcam/UVC mode as video input | 🔧 adapter wanted |
| Insta360 ONE X, X2, R, RS, X3, X4, X5 (360 cameras) | `osc_http`, address `192.168.42.1` | record, ISO, shutter, WB, battery — whatever your model answers. Insta360 [documents OSC for them](https://github.com/Insta360Develop/Insta360_OSC) and also has its own desktop SDK | ✅ | ⚠️ untested |
| Ricoh Theta and other OSC cameras | `osc_http` | record, ISO, shutter, WB, battery | ✅ | ⚠️ untested |
| DJI Osmo Action 4 / 5 Pro / 6, Osmo 360 | adapter wanted | DJI publishes a **Bluetooth** protocol (DJI R SDK) with an [official demo](https://github.com/dji-sdk/Osmo-GPS-Controller-Demo): start/stop recording, switch modes, read the camera status. Its command list has no ISO, shutter or white balance, so *Adjust for me* cannot drive them with it. Check DJI's licence before shipping an adapter. | via USB-webcam mode as video input | 🔧 possible, not written yet |
| DJI Osmo Pocket 3 | none | Not in the demo's list of supported cameras. | ✅ **as a video input** (USB webcam mode) | 🖥 monitor only |
| Panasonic LUMIX, Nikon, Fujifilm, others | none yet | Some expose HTTP/Wi-Fi interfaces documented by the community or vendor | via USB-webcam modes as video input | 🔧 adapters wanted |
| Anything else with an HTTP API | `custom_json` | whatever you describe | optional (one JPEG per request) | ⚠️ yours to verify |
| Any webcam / HDMI capture card | `video_input` | none (browser monitor only) | ✅ | ✅ |

If you verify an adapter on real hardware, open a pull request that flips `tested = True`, updates the table above and says which model/firmware you used.
