// Original menu illustrations, deliberately separate from catalogue facts.
export function DishArt({ name }: { name: string }) {
  const dosa = /dosa/i.test(name),
    rice = /rice/i.test(name),
    cubes = /paneer|chicken/i.test(name);
  return (
    <svg
      className="dishart"
      aria-hidden="true"
      viewBox="0 0 260 120"
      preserveAspectRatio="xMidYMid slice"
    >
      <rect
        width="260"
        height="120"
        fill={dosa ? "#d4dbc0" : rice ? "#f4dfbc" : "#ecd2ba"}
      />
      <g transform="rotate(-12 130 60)">
        <ellipse
          cx="132"
          cy="69"
          rx="94"
          ry="59"
          fill="#402716"
          opacity=".12"
        />
        <ellipse
          cx="130"
          cy="61"
          rx="94"
          ry="59"
          fill="#fffaf0"
          stroke="#fffcf7"
          strokeWidth="4"
        />
        <ellipse
          cx="130"
          cy="61"
          rx="78"
          ry="47"
          fill={
            dosa ? "#567943" : rice ? "#e8c886" : cubes ? "#b8491f" : "#e99825"
          }
        />
        {dosa ? (
          <>
            <path
              d="M43 38 L200 46 Q214 60 203 81 L43 77 Q25 60 43 38"
              fill="#ce7729"
            />
            <path d="M43 38 L200 46 L208 57 L37 52Z" fill="#ffce71" />
            <ellipse cx="44" cy="58" rx="12" ry="19" fill="#85401f" />
            <ellipse cx="44" cy="59" rx="10" ry="14" fill="#e69329" />
            <path
              d="M75 61 L191 68 M72 69 L155 72"
              stroke="#edab47"
              strokeWidth="4"
            />
          </>
        ) : null}
        {Array.from({ length: rice ? 190 : 45 }, (_, i) => {
          const a = i * 2.4,
            r = Math.sqrt(i / (rice ? 190 : 45)),
            x = 130 + Math.cos(a) * r * 69,
            y = 61 + Math.sin(a) * r * (dosa ? 13 : 40);
          return (
            <rect
              key={i}
              transform={`translate(${x} ${y}) rotate(${i * 77})`}
              width={rice ? 10 : cubes && !dosa && i % 4 === 1 ? 16 : 6}
              height={rice ? 3 : cubes && !dosa && i % 4 === 1 ? 15 : 3}
              rx="2"
              fill={
                rice
                  ? i % 14
                    ? "#fff6d9"
                    : "#658439"
                  : dosa
                    ? "#af571e"
                    : i % 4 === 1
                      ? "#ffda8a"
                      : i % 3
                        ? "#7c3817"
                        : "#577235"
              }
            />
          );
        })}
        <g transform="translate(177 95)">
          <circle r="20" fill="#fcfaea" />
          <circle r="15" fill="#ad3c18" />
          <circle cx="5" cy="-4" r="3" fill="#efa02b" />
        </g>
        <g transform="translate(88 24)">
          <circle r="17" fill="#faf6e4" />
          <circle r="13" fill="#88a152" />
          <path d="M-6 4Q-3 -7 6 -5Q4 5 -6 4" fill="#426031" />
        </g>
      </g>
    </svg>
  );
}
