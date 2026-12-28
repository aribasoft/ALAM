import logo from "../../assets/logo/logo-512.png";

// The source includes transparent padding and a wordmark below the penguin.
export function Logo({ compact = false }: { compact?: boolean }) {
  return (
    <svg
      viewBox={compact ? "152 96 216 216" : "108 92 296 328"}
      width={compact ? 36 : 108}
      height={compact ? 36 : 120}
      className={compact ? "shrink-0" : "mx-auto mb-4"}
      role={compact ? undefined : "img"}
      aria-hidden={compact}
      aria-label={compact ? undefined : "ALAM"}
    >
      <image href={logo} width="512" height="512" />
    </svg>
  );
}
