// A string of lights across the top of the page.
const COLORS = ["red", "gold", "green", "blue"];

export default function Lights() {
  return (
    <div className="lights" aria-hidden="true">
      {Array.from({ length: 40 }, (_, i) => (
        <span key={i} className={`bulb ${COLORS[i % COLORS.length]}`} style={{ animationDelay: `${(i * 0.37) % 2}s` }} />
      ))}
    </div>
  );
}
