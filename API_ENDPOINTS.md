# Olympus TG-5 Camera API Endpoints

Complete list of HTTP/CGI endpoints discovered from reverse engineering OI.Share and OI.Track apps.

Base URL: `http://192.168.0.10/`

## Camera Information

| Endpoint | Method | Description |
|----------|--------|-------------|
| `get_caminfo.cgi` | GET | Get camera model and basic info |
| `get_camprop.cgi` | GET | Get camera properties |
| `get_commandlist.cgi` | GET | Get list of supported commands |
| `get_connectmode.cgi` | GET | Get connection mode |
| `get_activate.cgi` | GET | Check camera activation status |

## A-GPS (Assisted GPS)

| Endpoint | Method | Description |
|----------|--------|-------------|
| `get_agpsinfo.cgi` | GET | Get A-GPS status and expiration |
| `send_agpsassistdata.cgi` | POST | Upload A-GPS binary data |
| `update_agpsassistdata.cgi` | GET | Update A-GPS expiration date |
| `set_utctimediff.cgi` | GET | Synchronize UTC time with camera |
| `check_gpsrecording.cgi` | GET | Check if GPS is recording |

## GPS Logs and Tracking

| Endpoint | Method | Description |
|----------|--------|-------------|
| `get_gpsloglist.cgi` | GET | Get list of GPS track logs |
| `get_gpsimglist.cgi` | GET | Get GPS-tagged images |
| `get_gpsrecordinglog.cgi` | GET | Get current GPS recording log |
| `get_gpssnsimglist.cgi` | GET | Get GPS sensor images |
| `get_gpsdivunit.cgi` | GET | Get GPS division unit |
| `exec_gpslogfiling.cgi` | GET | File GPS log |
| `req_storegpsinfo.cgi` | GET | Store GPS info to image |
| `req_attachexifgps.cgi` | GET | Attach GPS EXIF data |

## Sensor Logs (SNS)

| Endpoint | Method | Description |
|----------|--------|-------------|
| `check_snsrecording.cgi` | GET | Check if sensor recording active |
| `get_snsloglist.cgi` | GET | Get list of sensor logs |
| `get_snsrecordinglog.cgi` | GET | Get current sensor recording log |
| `exec_snslogfiling.cgi` | GET | File sensor log |

## Image Transfer

| Endpoint | Method | Description |
|----------|--------|-------------|
| `get_imglist.cgi` | GET | List images in directory |
| `get_rsvimglist.cgi` | GET | Get reserved image list |
| `get_thumbnail.cgi` | GET | Get image thumbnail |
| `thumbnail.cgi` | GET | Alternative thumbnail endpoint |
| `get_screennail.cgi` | GET | Get screen-size preview |
| `get_resizeimg.cgi` | GET | Get resized image |
| `get_resizeimg_witherr.cgi` | GET | Get resized image with error info |
| `get_exif.cgi` | GET | Get EXIF metadata |
| `get_dcffilenum.cgi` | GET | Get DCF file number |

## Image Management

| Endpoint | Method | Description |
|----------|--------|-------------|
| `exec_erase.cgi` | GET | Delete files/images |
| `clear_resvflg.cgi` | GET | Clear reserved flag |
| `get_playtargetslot.cgi` | GET | Get playback target slot |
| `set_playtargetslot.cgi` | GET | Set playback target slot |
| `check_mountmedia.cgi` | GET | Check if media is mounted |
| `get_unusedcapacity.cgi` | GET | Get free space on card |

## Live View Streaming

| Endpoint | Method | Description |
|----------|--------|-------------|
| `exec_takemisc.cgi?com=startliveview&port=PORT` | GET | Start live view stream |
| `exec_takemisc.cgi?com=stopliveview` | GET | Stop live view stream |
| `exec_takemisc.cgi?com=getrecview` | GET | Get recording view |
| `ready_moviestream.cgi` | GET | Prepare movie stream |
| `start_moviestream.cgi` | GET | Start movie stream |
| `start_moviestreamts.cgi` | GET | Start movie stream (TS format) |
| `stop_moviestream.cgi` | GET | Stop movie stream |
| `exit_moviestream.cgi` | GET | Exit movie streaming mode |
| `get_moviestreaminfo.cgi` | GET | Get movie stream info |

## Remote Control / Shutter

| Endpoint | Method | Description |
|----------|--------|-------------|
| `exec_shutter.cgi?com=1strelease` | GET | Half-press shutter (focus) |
| `exec_shutter.cgi?com=2ndpush` | GET | Full-press shutter (capture) |
| `exec_shutter.cgi?com=2ndrelease` | GET | Release shutter |
| `set_takemode.cgi` | GET | Set shooting mode |

## Movie/Video Operations

| Endpoint | Method | Description |
|----------|--------|-------------|
| `exec_takemotion.cgi` | GET | Take motion/video |
| `exec_movietrimresize.cgi` | GET | Trim/resize movie |
| `cancel_trimresize.cgi` | GET | Cancel trim/resize operation |
| `get_trimresizeprocstatus.cgi` | GET | Get trim/resize status |
| `get_movfileinfo.cgi` | GET | Get movie file info |

## Camera Settings (MySet Backup/Restore)

| Endpoint | Method | Description |
|----------|--------|-------------|
| `get_mysetdatamodekind.cgi` | GET | Get MySet data mode kind |
| `get_mysetdatasize.cgi` | GET | Get MySet data size |
| `get_mysetname.cgi` | GET | Get MySet name |
| `set_mysetdatasize.cgi` | GET | Set MySet data size |
| `request_getmysetdata.cgi` | GET | Request MySet backup |
| `get_partialmysetdata.cgi` | GET | Get partial MySet data |
| `request_restoremysetdata.cgi` | POST | Restore MySet data |
| `send_partialmysetdata.cgi` | POST | Send partial MySet data |
| `get_mysetbackupstate.cgi` | GET | Get MySet backup state |
| `get_mysetrestorestate.cgi` | GET | Get MySet restore state |
| `set_camprop.cgi` | GET | Set camera property |

## Firmware Update

| Endpoint | Method | Description |
|----------|--------|-------------|
| `fwup_check.cgi` | GET | Check if firmware update available |
| `fwup_getversions.cgi` | GET | Get firmware versions |
| `fwup_getfirmstatus.cgi` | GET | Get firmware status |
| `fwup_sendinfo.cgi` | POST | Send firmware update info |
| `fwup_sendsplit.cgi` | POST | Send firmware split data |
| `fwup_update.cgi` | POST | Execute firmware update |
| `fwup_updatemode.cgi` | GET | Enter firmware update mode |

## Camera Control

| Endpoint | Method | Description |
|----------|--------|-------------|
| `switch_cammode.cgi` | GET | Switch camera mode (play/rec) |
| `exec_pwoff.cgi` | GET | Power off camera |
| `exec_reboot.cgi` | GET | Reboot camera |
| `set_timeout.cgi` | GET | Set connection timeout |

## Logging / Diagnostics

| Endpoint | Method | Description |
|----------|--------|-------------|
| `get_cameraloginfo.cgi` | GET | Get camera log information |
| `get_partialcameralogdata.cgi` | GET | Get partial camera log data |
| `clear_cameralogdata.cgi` | GET | Clear camera log data |

## Parameter Examples

### A-GPS Time Sync
```
/set_utctimediff.cgi?utctime=20251113T120000&diff=+0100
```
- `utctime`: YYYYMMDDTHHMMSS format
- `diff`: Timezone offset (+/-HHMM)

### A-GPS Expiration
```
/update_agpsassistdata.cgi?expiration-date=20251218
```
- `expiration-date`: YYYYMMDD format

### Image List
```
/get_imglist.cgi?DIR=/DCIM/100OLYMP
```
- `DIR`: Directory path

### Erase Files
```
/exec_erase.cgi?DIR=/DCIM/100OLYMP&FILE=P1234567.JPG
```

### Live View
```
/exec_takemisc.cgi?com=startliveview&port=5555
```
- `port`: UDP port for RTP stream

### Camera Mode
```
/switch_cammode.cgi?mode=play
/switch_cammode.cgi?mode=rec
/switch_cammode.cgi?mode=maintenance
```

## Response Format

Most endpoints return XML responses:

```xml
<?xml version="1.0"?>
<response>
  <status>ok</status>
  <!-- endpoint-specific data -->
</response>
```

## Notes

1. **No Authentication** - All endpoints are unencrypted HTTP with no auth
2. **Fixed IP** - Camera always uses 192.168.0.10
3. **Synchronous** - Most operations return immediately, some (like firmware update) may take time
4. **Error Handling** - Limited error reporting, check status codes
5. **Binary Data** - Some endpoints (A-GPS, firmware, MySet) accept binary POST data

## Tested Endpoints

- ✓ `get_caminfo.cgi` - Working, returns model
- ✓ `get_agpsinfo.cgi` - Working, returns expiration date
- ✓ `send_agpsassistdata.cgi` - Working via USB Storage (file-based)
- ⚠ Firmware version not returned by `get_caminfo.cgi`

## Untested Endpoints

Most endpoints not yet tested with actual camera. Use at your own risk.

## References

- Reverse engineered from OI.Share and OI.Track APK files
- OPC (Olympus Protocol Communication) specification (unofficial)
