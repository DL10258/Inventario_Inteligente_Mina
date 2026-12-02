import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { MainLayout } from './components/layout/MainLayout';
import { LimaLogisticsPage } from './pages/LimaLogisticsPage';
import { MineOperationsPage } from './pages/MineOperationsPage';

export function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route element={<MainLayout />}>
          <Route index element={<Navigate to="/operaciones-mina" replace />} />
          <Route path="/operaciones-mina" element={<MineOperationsPage />} />
          <Route path="/logistica-lima" element={<LimaLogisticsPage />} />
          <Route path="*" element={<Navigate to="/operaciones-mina" replace />} />
        </Route>
      </Routes>
    </BrowserRouter>
  );
}
