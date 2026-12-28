import type { ReactNode } from "react";
import { Activity } from "lucide-react";
import { Link } from "react-router-dom";
import { Logo } from "./Logo";

function ServerNetwork() {
  return (
    <svg viewBox="0 0 600 360" className="w-full" aria-hidden="true">
      <defs>
        <linearGradient id="top" x2="1" y2="1">
          <stop stopColor="#286ad7" />
          <stop offset="1" stopColor="#0b245a" />
        </linearGradient>
        <linearGradient id="face">
          <stop stopColor="#12316c" />
          <stop offset=".49" stopColor="#1b509d" />
          <stop offset=".51" stopColor="#0c2456" />
          <stop offset="1" stopColor="#07193f" />
        </linearGradient>
        <g id="unit" strokeLinejoin="round" strokeWidth="1.5">
          <path
            d="M-104 0V34L0 88L104 34V0Z"
            fill="url(#face)"
            stroke="#3374cc"
          />
          <path
            d="M-104 0L0 -54L104 0L0 54Z"
            fill="url(#top)"
            stroke="#60acff"
          />
          <path
            d="M-93 16l38 20"
            stroke="#53ffea"
            strokeWidth="4"
            strokeLinecap="round"
          />
          {[0, 1, 2].map((i) => (
            <circle
              key={i}
              cx={-34 + i * 9}
              cy={47 + i * 4.7}
              r="2.5"
              fill="#76eaff"
            />
          ))}
          {Array.from({ length: 9 }, (_, i) => (
            <path
              key={i}
              d={`M${38 + i * 6} ${46 - i * 3.12}v13`}
              stroke="#3f78c5"
              strokeWidth="3"
            />
          ))}
        </g>
        <g id="node">
          <use href="#unit" y="43" />
          <use href="#unit" />
          <path
            d="M-40 0L0 -20L40 0L0 20Z"
            fill="#448ffa"
            stroke="#85dbff"
            strokeWidth="2"
          />
        </g>
        <g id="branch" fill="none" strokeLinejoin="round">
          <path
            d="M300 270L142 188V160L80 128M300 226L112 324L34 283M300 290L210 337"
            stroke="#2262b5"
            strokeWidth="1.5"
          />
          <path
            d="M300 245L146 165V129L84 97M300 210L128 300L82 276"
            stroke="#42d9fb"
            strokeWidth="2"
          />
          <circle cx="155" cy="286" r="4" fill="#95ffff" />
          <circle cx="146" cy="145" r="4" fill="#95ffff" />
          <use href="#node" transform="translate(84 60) scale(.48)" />
          <use href="#node" transform="translate(82 230) scale(.48)" />
        </g>
      </defs>
      <use href="#branch" />
      <use href="#branch" transform="translate(600) scale(-1 1)" />
      <g transform="translate(300 107)">
        <path
          d="M-130 129L0 61L130 129L0 197Z"
          fill="#134493"
          stroke="#3586ff"
        />
        <path
          d="M-114 129L0 70L114 129L0 188Z"
          fill="#3ce8ff"
          style={{ filter: "blur(9px)" }}
        />
        {[92, 46, 0].map((y) => (
          <use href="#unit" y={y} key={y} />
        ))}
        <path
          d="M-33 -13L-12 0L-33 13M1 13H31"
          fill="none"
          stroke="#aeffff"
          strokeWidth="7"
          strokeLinejoin="round"
          strokeLinecap="round"
        />
      </g>
    </svg>
  );
}

export function LoginLayout({ children }: { children: ReactNode }) {
  return (
    <div className="login relative grid min-h-dvh bg-white lg:grid-cols-2">
      <div className="absolute inset-x-0 top-0 z-10 flex items-center justify-between px-6 py-5 sm:px-[4%] sm:py-8">
        <Link
          to="/"
          className="flex items-center gap-2.5 text-2xl font-bold tracking-wide lg:text-white"
          aria-label="ALAM home"
        >
          <span role="img" aria-label="ALAM">
            <Logo compact />
          </span>
          ALAM
        </Link>
        <Link
          to="/status"
          className="flex items-center gap-2 text-sm font-medium text-slate-600 hover:text-blue-700"
        >
          <Activity size={17} />
          System status
        </Link>
      </div>
      <aside className="login-art hidden lg:flex flex-col justify-center items-center px-[9%] pt-24 pb-10">
        <div className="max-w-xl w-full">
          <h2 className="text-[clamp(2rem,3.25vw,3.6rem)] font-semibold leading-[1.14] tracking-tight text-white">
            Manage Linux servers
            <br />
            <span className="text-cyan-300">from one place.</span>
          </h2>
          <p className="mt-5 text-blue-100 leading-relaxed text-lg">
            Automate routine tasks across your infrastructure.
          </p>
          <div className="mt-[5vh]">
            <ServerNetwork />
          </div>
        </div>
      </aside>
      <div className="flex items-center justify-center px-6 pt-24 pb-10 sm:px-12">
        {children}
      </div>
    </div>
  );
}
