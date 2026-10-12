// MindSkills uslubidagi oq chiziqli ikonkalar (pastki navbar uchun).
interface P { size?: number; }
const base = (size = 26) => ({ width: size, height: size, viewBox: "0 0 24 24", fill: "none",
  stroke: "currentColor", strokeWidth: 2, strokeLinecap: "round" as const, strokeLinejoin: "round" as const });

export const GamesIcon = ({ size }: P) => (
  <svg {...base(size)}>
    <rect x="3" y="3" width="7" height="7" rx="2" /><rect x="14" y="3" width="7" height="7" rx="2" />
    <rect x="3" y="14" width="7" height="7" rx="2" /><rect x="14" y="14" width="7" height="7" rx="2" />
  </svg>
);

export const TrophyIcon = ({ size }: P) => (
  <svg {...base(size)}>
    <path d="M6 4h12v4a6 6 0 0 1-12 0V4Z" /><path d="M6 6H3v2a3 3 0 0 0 3 3" />
    <path d="M18 6h3v2a3 3 0 0 1-3 3" /><path d="M12 14v4" /><path d="M8 21h8" /><path d="M9 21a3 3 0 0 1 6 0" />
  </svg>
);

export const MedalIcon = ({ size }: P) => (
  <svg {...base(size)}>
    <path d="M7 3 4.5 9" /><path d="M17 3l2.5 6" /><path d="M8 3h8" />
    <circle cx="12" cy="15" r="6" /><path d="M12 12.5l1 2 2 .3-1.5 1.4.4 2L12 17.2l-1.9 1 .4-2L9 14.8l2-.3 1-2Z" />
  </svg>
);

export const FriendsIcon = ({ size }: P) => (
  <svg {...base(size)}>
    <circle cx="9" cy="8" r="3.2" /><path d="M3.5 20a5.5 5.5 0 0 1 11 0" />
    <path d="M16 5.2a3.2 3.2 0 0 1 0 5.6" /><path d="M17.5 14.4A5.5 5.5 0 0 1 20.5 20" />
  </svg>
);

export const ProfileIcon = ({ size }: P) => (
  <svg {...base(size)}>
    <circle cx="12" cy="8" r="4" /><path d="M4.5 20a7.5 7.5 0 0 1 15 0" />
  </svg>
);
