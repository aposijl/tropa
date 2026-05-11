import React from 'react';
import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  Filler,
  Tooltip,
} from 'chart.js';
import { Line } from 'react-chartjs-2';

ChartJS.register(CategoryScale, LinearScale, PointElement, LineElement, Filler, Tooltip);

interface ElevationChartProps {
  elevationProfile: { km: number; elevation: number }[];
}

const ElevationChart: React.FC<ElevationChartProps> = ({ elevationProfile }) => {
  const data = {
    labels: elevationProfile.map((p) => `${p.km} km`),
    datasets: [
      {
        data: elevationProfile.map((p) => p.elevation),
        borderColor: '#2d6a2d',
        backgroundColor: 'rgba(45, 106, 45, 0.12)',
        fill: true,
        tension: 0.4,
        pointRadius: 4,
        pointBackgroundColor: '#2d6a2d',
        pointBorderColor: '#fff',
        pointBorderWidth: 1.5,
      },
    ],
  };

  const options = {
    responsive: true,
    plugins: {
      legend: { display: false },
      tooltip: {
        callbacks: {
          label: (ctx: any) => `${ctx.parsed.y} m`,
        },
      },
    },
    scales: {
      x: {
        title: { display: true, text: 'Distance (km)', color: '#888', font: { size: 11 } },
        grid: { color: '#f0f0f0' },
        ticks: { color: '#888', font: { size: 11 } },
      },
      y: {
        title: { display: true, text: 'Elevation (m)', color: '#888', font: { size: 11 } },
        grid: { color: '#f0f0f0' },
        ticks: { color: '#888', font: { size: 11 } },
      },
    },
  } as const;

  return (
    <div style={styles.wrapper}>
      <Line data={data} options={options} />
    </div>
  );
};

const styles: Record<string, React.CSSProperties> = {
  wrapper: {
    width: '100%',
    paddingTop: 4,
  },
};

export default ElevationChart;
