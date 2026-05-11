import React from 'react';
import 'leaflet/dist/leaflet.css';
import { MapContainer, TileLayer, Polyline, Popup } from 'react-leaflet';

export interface MapRoute {
  id: string;
  name: string;
  coords: [number, number][]; // [lat, lng][]
  color: string;
  selected?: boolean;
}

interface RouteMapProps {
  routes: MapRoute[];
  onRouteClick?: (id: string) => void;
}

const CARPATHIANS: [number, number] = [48.15, 24.5];

const RouteMap: React.FC<RouteMapProps> = ({ routes, onRouteClick }) => {
  const anySelected = routes.some((r) => r.selected);

  return (
    <MapContainer center={CARPATHIANS} zoom={9} style={styles.map}>
      <TileLayer
        url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
        attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
      />

      {routes.map((route) => {
        const isSelected = !!route.selected;
        const isDimmed = anySelected && !isSelected;

        return (
          <Polyline
            key={route.id}
            positions={route.coords}
            pathOptions={{
              color: route.color,
              weight: isSelected ? 6 : 3,
              opacity: isDimmed ? 0.25 : 1,
            }}
            eventHandlers={{
              click: () => onRouteClick?.(route.id),
            }}
          >
            <Popup>
              <div style={styles.popup}>
                <span style={{ ...styles.dot, background: route.color }} />
                <strong style={styles.popupName}>{route.name}</strong>
              </div>
            </Popup>
          </Polyline>
        );
      })}
    </MapContainer>
  );
};

const styles: Record<string, React.CSSProperties> = {
  map: {
    height: '100%',
    width: '100%',
  },
  popup: {
    display: 'flex',
    alignItems: 'center',
    gap: 8,
    padding: '2px 4px',
    whiteSpace: 'nowrap',
  },
  dot: {
    flexShrink: 0,
    width: 10,
    height: 10,
    borderRadius: '50%',
  },
  popupName: {
    fontSize: 13,
    color: '#1a3a1a',
  },
};

export default RouteMap;
