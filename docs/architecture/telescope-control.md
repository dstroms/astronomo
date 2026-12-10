# Telescope control during a visit

How `execute_observation` commands the Seestar. The mission around this step is drawn once, in [Architecture](../architecture.md#how-a-mission-runs). This diagram starts at the visit. Dashed edges are the two slews that can happen after a frame.

```mermaid
flowchart LR
  subgraph visit["The visit<br/>execute_observation"]
    capture["Connect and capture"]
    watch["Frame watch<br/>12 stars since frame 1"]
    pointing["Pointing check<br/>frame 1, local solve, up to 2"]
    drift["Drift re-centre<br/>150 px or lost light, max 12"]
  end

  subgraph scope["Alpaca, port 32323, device 0"]
    slew["Slew<br/>unpark, axis move, then track"]
    focus["Focus once"]
    expose["Expose<br/>gain set, filter unselected"]
    release["Release<br/>disconnect, park if stopped"]
  end

  subgraph written["Written by the visit"]
    fits["FITS frames"]
    reports["Setup and watch notes"]
  end

  capture --> slew
  slew --> focus
  focus --> expose
  expose --> watch
  watch --> pointing
  watch --> drift
  pointing -. "slew again" .-> slew
  drift -. "next frame" .-> expose
  expose -- frames --> fits
  watch -- notes --> reports
```

## What the picture says

Choosing a target, waiting on the weather, and reducing the frames are the mission diagram. This one is only the visit.

On the Alpaca door (`seestar.local`, port 32323, device 0) a visit runs in this order:

1. Connect.
2. Slew. Unpark, then `slewtocoordinatesasync`, with right ascension in hours, then turn tracking on. That slew does not plate-solve, so the mount can report itself on target while the camera is still degrees off.
3. Set the camera gain. The filter is left unselected.
4. Focus once, before the first exposure. A later pointing correction does not focus again.
5. Expose, wait until the image is ready, and write one FITS file. The stop flag is read before each exposure.
6. Frame 1 is solved locally, because Alpaca has no solver call. Off the chip, up to two correction slews (`POINTING_MAX_NUDGES`) restart the capture. On the chip but off centre, that correction is optional, and after the allowed tries the sequence continues where it is.
7. Later frames are watched against twelve stars from frame 1. Past 150 px (`FIELD_RECENTRE_PX`), or when the followed light is gone while the sky is unchanged, the frame is solved and the mount is re-centred between exposures. At most 12 tries, at least 2 frames apart. A solution that puts the target more than 30 arcmin off centre is left alone.
8. Release. A finished visit disconnects and leaves the mount at the last slew. Park runs for an operator stop, or when the capture exits with an error.

JSON-RPC on port 4700 is the other built-in door. Firmware 7.18 and later ignore it until the client signs a challenge, which this driver does not do ([firmware and authentication](../notes/firmware-and-authentication.md)).
