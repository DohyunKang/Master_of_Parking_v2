import { useEffect, useRef, useState } from 'react';
import { useTranslation } from 'react-i18next';

const GOOGLE_MAPS_API_KEY = import.meta.env.VITE_GOOGLE_MAPS_API_KEY;

export default function NearbyParkingPage() {
  const { t } = useTranslation();
  const mapRef = useRef(null);
  const [map, setMap] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    if (!GOOGLE_MAPS_API_KEY) {
      setError(t('nearby.apiKeyMissing'));
      setLoading(false);
      return;
    }

    // 이미 로드됐는지 확인
    if (window.google?.maps) {
      setTimeout(() => initMap(), 100);
      return;
    }

    // 이미 script 태그가 있는지 확인
    const existingScript = document.querySelector(`script[src*="maps.googleapis.com"]`);
    if (existingScript) {
      existingScript.addEventListener('load', () => {
        setTimeout(() => initMap(), 100);
      });
      return;
    }

    // Google Maps SDK 로드 (Places 없이)
    const script = document.createElement('script');
    script.src = `https://maps.googleapis.com/maps/api/js?key=${GOOGLE_MAPS_API_KEY}`;
    script.async = true;
    script.defer = true;

    script.onload = () => {
      setTimeout(() => initMap(), 100);
    };

    script.onerror = () => {
      setError(t('nearby.loadFailed'));
      setLoading(false);
    };

    document.head.appendChild(script);
  }, [t]);

  const initMap = () => {
    console.log('initMap called');
    if (!mapRef.current) {
      console.log('mapRef.current is null');
      return;
    }

    // 서울시청 고정 (위치 권한 불필요)
    console.log('Using Seoul City Hall location');
    createMap(37.5665, 126.9780);
  };

  const createMap = (lat, lng) => {
    console.log('createMap called with:', lat, lng);
    
    if (!window.google?.maps) {
      console.error('Google Maps not loaded!');
      setError(t('nearby.libNotLoaded'));
      setLoading(false);
      return;
    }

    console.log('Creating map instance...');
    const mapInstance = new window.google.maps.Map(mapRef.current, {
      center: { lat, lng },
      zoom: 15,
      // 모든 POI(관심지점) 마커 숨김 - 깔끔한 지도
      styles: [
        { featureType: 'all', elementType: 'geometry', stylers: [{ color: '#242f3e' }] },
        { featureType: 'all', elementType: 'labels.text.stroke', stylers: [{ color: '#242f3e' }] },
        { featureType: 'all', elementType: 'labels.text.fill', stylers: [{ color: '#746855' }] },
        { featureType: 'water', elementType: 'geometry', stylers: [{ color: '#17263c' }] },
        { featureType: 'poi', stylers: [{ visibility: 'off' }] },
        { featureType: 'transit', stylers: [{ visibility: 'off' }] },
      ],
      disableDefaultUI: false,
      mapTypeControl: false,
      streetViewControl: false,
    });

    setMap(mapInstance);

    // 현재 위치 마커
    new window.google.maps.Marker({
      position: { lat, lng },
      map: mapInstance,
      title: t('nearby.currentLocation'),
      icon: {
        path: window.google.maps.SymbolPath.CIRCLE,
        scale: 10,
        fillColor: '#4285F4',
        fillOpacity: 1,
        strokeColor: '#ffffff',
        strokeWeight: 3,
      },
    });

    // 공용 주차장 (빨간색)
    const publicParkings = [
      { lat: lat + 0.005, lng: lng + 0.005, name: t('nearby.publicParking1'), spaces: t('nearby.capacity50') },
      { lat: lat - 0.003, lng: lng + 0.007, name: t('nearby.publicParking2'), spaces: t('nearby.capacity120') },
      { lat: lat + 0.008, lng: lng - 0.004, name: t('nearby.publicParking3'), spaces: t('nearby.capacity80') },
    ];

    // 사설 주차장 (파란색)
    const privateParkings = [
      { lat: lat - 0.005, lng: lng - 0.005, name: t('nearby.privateParking1'), spaces: t('nearby.capacity30') },
      { lat: lat + 0.003, lng: lng - 0.008, name: t('nearby.privateParking2'), spaces: t('nearby.capacity60') },
      { lat: lat - 0.007, lng: lng + 0.003, name: t('nearby.privateParking3'), spaces: t('nearby.capacity40') },
    ];

    const publicLabel = t('nearby.public');
    const privateLabel = t('nearby.private');

    // 공용 주차장 마커 (빨간색)
    publicParkings.forEach((parking) => {
      const marker = new window.google.maps.Marker({
        position: { lat: parking.lat, lng: parking.lng },
        map: mapInstance,
        title: parking.name,
        icon: {
          path: window.google.maps.SymbolPath.CIRCLE,
          scale: 10,
          fillColor: '#EF4444',
          fillOpacity: 0.9,
          strokeColor: '#ffffff',
          strokeWeight: 2,
        },
        label: {
          text: 'P',
          color: 'white',
          fontWeight: 'bold',
          fontSize: '11px',
        },
      });

      const infowindow = new window.google.maps.InfoWindow({
        content: `
          <div style="padding: 8px; max-width: 200px;">
            <div style="display: flex; align-items: center; gap: 6px; margin-bottom: 4px;">
              <span style="background: #EF4444; color: white; padding: 2px 6px; border-radius: 4px; font-size: 10px; font-weight: bold;">${publicLabel}</span>
              <h3 style="margin: 0; font-size: 14px; font-weight: bold;">${parking.name}</h3>
            </div>
            <p style="margin: 0; font-size: 12px; color: #666;">${parking.spaces}</p>
          </div>
        `,
      });

      marker.addListener('click', () => {
        infowindow.open(mapInstance, marker);
      });
    });

    // 사설 주차장 마커 (파란색)
    privateParkings.forEach((parking) => {
      const marker = new window.google.maps.Marker({
        position: { lat: parking.lat, lng: parking.lng },
        map: mapInstance,
        title: parking.name,
        icon: {
          path: window.google.maps.SymbolPath.CIRCLE,
          scale: 10,
          fillColor: '#3B82F6',
          fillOpacity: 0.9,
          strokeColor: '#ffffff',
          strokeWeight: 2,
        },
        label: {
          text: 'P',
          color: 'white',
          fontWeight: 'bold',
          fontSize: '11px',
        },
      });

      const infowindow = new window.google.maps.InfoWindow({
        content: `
          <div style="padding: 8px; max-width: 200px;">
            <div style="display: flex; align-items: center; gap: 6px; margin-bottom: 4px;">
              <span style="background: #3B82F6; color: white; padding: 2px 6px; border-radius: 4px; font-size: 10px; font-weight: bold;">${privateLabel}</span>
              <h3 style="margin: 0; font-size: 14px; font-weight: bold;">${parking.name}</h3>
            </div>
            <p style="margin: 0; font-size: 12px; color: #666;">${parking.spaces}</p>
          </div>
        `,
      });

      marker.addListener('click', () => {
        infowindow.open(mapInstance, marker);
      });
    });

    setLoading(false);
  };

  return (
    <div className="h-screen bg-gray-900 flex flex-col">
      <div className="bg-gray-800 border-b border-gray-700 px-6 py-4">
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-2xl font-bold text-white">{t('nearby.title')}</h1>
            <p className="text-gray-400 text-sm mt-1">{t('nearby.subtitle')}</p>
          </div>
          <div className="flex gap-4 text-sm">
            <div className="flex items-center gap-2">
              <div className="w-4 h-4 rounded-full bg-red-500 border-2 border-white"></div>
              <span className="text-gray-300">{t('nearby.public')}</span>
            </div>
            <div className="flex items-center gap-2">
              <div className="w-4 h-4 rounded-full bg-blue-500 border-2 border-white"></div>
              <span className="text-gray-300">{t('nearby.private')}</span>
            </div>
          </div>
        </div>
      </div>

      <div className="flex-1 relative">
        {/* 지도 div는 항상 렌더링 (mapRef 유지) */}
        <div ref={mapRef} className="w-full h-full"></div>

        {/* 로딩 오버레이 */}
        {loading && !error && (
          <div className="absolute inset-0 flex items-center justify-center bg-gray-900 z-10">
            <div className="text-center">
              <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-500 mx-auto mb-4"></div>
              <p className="text-gray-400">{t('nearby.loadingMap')}</p>
            </div>
          </div>
        )}

        {/* 에러 오버레이 */}
        {error && (
          <div className="absolute inset-0 flex items-center justify-center bg-gray-900 z-10">
            <div className="text-center max-w-md px-4">
              <div className="text-red-500 text-5xl mb-4">⚠️</div>
              <h2 className="text-xl font-bold text-white mb-2">{t('nearby.cannotLoad')}</h2>
              <p className="text-gray-400 text-sm">{error}</p>
            </div>
          </div>
        )}
      </div>

      <div className="bg-gray-800 border-t border-gray-700 px-6 py-3">
        <p className="text-xs text-gray-500 text-center">
          {t('nearby.clickMarkerHint')}
        </p>
      </div>
    </div>
  );
}
