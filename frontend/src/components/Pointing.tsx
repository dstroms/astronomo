import { Badge } from "./ui";

/**
 * Where the telescope will have to point for one target across its window (core/pointing.py).
 * A prediction from the site and the coordinates: it is labelled so, and nothing here moves the telescope.
 */
export default function Pointing({ pointing }: { pointing?: any }) {
  if (!pointing) return null;
  const ok = pointing.status === "ok";
  const checked = ok && pointing.horizon_known;
  return (
    <div className="pointing small" style={{ marginTop: 8 }}>
      <div className="row" style={{ gap: 8 }}>
        <span className="eyebrow">Where it will point</span>
        <Badge slot="gray">prediction</Badge>
        {checked && <Badge slot={pointing.crosses_horizon ? "orange" : "green"}>{pointing.crosses_horizon ? "crosses your horizon" : "clear of your horizon"}</Badge>}
        {ok && !pointing.horizon_known && <Badge slot="gray">no horizon saved</Badge>}
      </div>
      <div style={{ marginTop: 3 }}>{pointing.text}</div>
      {ok && (
        <details className="why">
          <summary>Start, middle and end</summary>
          <div className="body">
            <div className="tablewrap">
              <table>
                <thead>
                  <tr><th></th><th>Time</th><th>Direction</th><th>Azimuth</th><th>Height</th>{pointing.horizon_known && <th>Saved horizon</th>}</tr>
                </thead>
                <tbody>
                  {(pointing.points || []).map((p: any) => (
                    <tr key={p.label}>
                      <td>{p.label}</td>
                      <td>{p.when}</td>
                      <td>{p.compass}</td>
                      <td className="mono">{Math.round(p.az_deg)}°</td>
                      <td className="mono">{Math.round(p.alt_deg)}°</td>
                      {pointing.horizon_known && <td className="mono">{p.horizon_deg != null ? `${Math.round(p.horizon_deg)}° ${p.clear ? "(clear)" : "(blocked)"}` : ""}</td>}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <p className="muted small">Azimuth runs from north through east, the way the horizon is typed.</p>
            {pointing.moves_a_lot && (pointing.track || []).length > 0 && (
              <p className="muted small">
                It moves a lot, so the path is: {pointing.track
                  .filter((_: any, i: number, all: any[]) => i % Math.max(1, Math.floor(all.length / 6)) === 0 || i === all.length - 1)
                  .map((p: any) => `${Math.round(p.az_deg)}° / ${Math.round(p.alt_deg)}° up`).join(", then ")}.
              </p>
            )}
            <p className="muted small">{pointing.note}</p>
          </div>
        </details>
      )}
    </div>
  );
}
