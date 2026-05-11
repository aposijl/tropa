import React from 'react';

type SafetyLevel = 'SAFE' | 'CAUTION' | 'DANGEROUS';

interface SafetyBadgeProps {
  level: SafetyLevel;
  score: number;
}

const CONFIG: Record<SafetyLevel, { icon: string; label: string; bg: string; text: string; border: string }> = {
  SAFE:      { icon: '✅', label: 'Safe',      bg: '#f0faf0', text: '#1a6a1a', border: '#99dd99' },
  CAUTION:   { icon: '⚠️', label: 'Caution',   bg: '#fffbf0', text: '#7a4400', border: '#ffc04d' },
  DANGEROUS: { icon: '🚫', label: 'Dangerous', bg: '#fff0f0', text: '#aa1111', border: '#ff9999' },
};

const SafetyBadge: React.FC<SafetyBadgeProps> = ({ level, score }) => {
  const { icon, label, bg, text, border } = CONFIG[level];
  return (
    <span style={{ ...styles.badge, background: bg, color: text, border: `1px solid ${border}` }}>
      <span style={styles.icon}>{icon}</span>
      {label}
      <span style={{ ...styles.score, color: text }}>{score}</span>
    </span>
  );
};

const styles: Record<string, React.CSSProperties> = {
  badge: {
    display: 'inline-flex',
    alignItems: 'center',
    gap: 5,
    padding: '3px 10px',
    borderRadius: 999,
    fontSize: 12,
    fontWeight: 600,
    whiteSpace: 'nowrap',
  },
  icon: {
    fontSize: 13,
    lineHeight: 1,
  },
  score: {
    fontSize: 11,
    fontWeight: 700,
    opacity: 0.8,
  },
};

export default SafetyBadge;
