import React from 'react';

interface MatchGaugeProps {
  score: number;
  size?: number;
  strokeWidth?: number;
  fontSize?: string;
  showLabel?: boolean;
}

export const MatchGauge: React.FC<MatchGaugeProps> = ({
  score,
  size = 120,
  strokeWidth = 10,
  fontSize = '1.75rem',
  showLabel = true
}) => {
  const radius = (size - strokeWidth) / 2;
  const circumference = radius * 2 * Math.PI;
  const offset = circumference - (score / 100) * circumference;

  // Determine colors based on score
  let strokeColor = 'hsl(350, 80%, 55%)'; // Red (Danger)
  let glowColor = 'rgba(239, 68, 68, 0.2)';
  
  if (score >= 90) {
    strokeColor = 'hsl(152, 75%, 45%)'; // Green (Success)
    glowColor = 'rgba(16, 185, 129, 0.25)';
  } else if (score >= 75) {
    strokeColor = 'hsl(187, 85%, 45%)'; // Blue (Secondary)
    glowColor = 'rgba(14, 165, 233, 0.25)';
  } else if (score >= 60) {
    strokeColor = 'hsl(38, 92%, 50%)'; // Gold/Amber (Warning)
    glowColor = 'rgba(245, 158, 11, 0.2)';
  }

  return (
    <div style={{ ...styles.container, width: size, height: size }}>
      <svg width={size} height={size} style={styles.svg}>
        {/* Background Circle */}
        <circle
          stroke="rgba(255, 255, 255, 0.03)"
          fill="transparent"
          strokeWidth={strokeWidth}
          r={radius}
          cx={size / 2}
          cy={size / 2}
        />
        {/* Foreground Progress Circle */}
        <circle
          stroke={strokeColor}
          fill="transparent"
          strokeWidth={strokeWidth}
          strokeDasharray={circumference}
          strokeDashoffset={offset}
          strokeLinecap="round"
          r={radius}
          cx={size / 2}
          cy={size / 2}
          style={{
            ...styles.progressCircle,
            filter: `drop-shadow(0 0 6px ${glowColor})`
          }}
        />
      </svg>

      {/* Center Label */}
      <div style={styles.labelContainer}>
        <span style={{ ...styles.percentageText, fontSize, color: strokeColor }}>
          {Math.round(score)}%
        </span>
        {showLabel && <span style={styles.labelText}>MATCH</span>}
      </div>
    </div>
  );
};

const styles: Record<string, React.CSSProperties> = {
  container: {
    position: 'relative',
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'center',
  },
  svg: {
    transform: 'rotate(-90deg)',
    transition: 'all 0.3s ease',
  },
  progressCircle: {
    transition: 'stroke-dashoffset 0.8s cubic-bezier(0.4, 0, 0.2, 1)',
  },
  labelContainer: {
    position: 'absolute',
    display: 'flex',
    flexDirection: 'column',
    alignItems: 'center',
    justifyContent: 'center',
  },
  percentageText: {
    fontFamily: "'Outfit', sans-serif",
    fontWeight: 800,
    lineHeight: 1,
  },
  labelText: {
    fontFamily: "'Inter', sans-serif",
    fontSize: '0.65rem',
    fontWeight: 700,
    color: '#94a3b8',
    letterSpacing: '0.1em',
    marginTop: '0.2rem',
  },
};
