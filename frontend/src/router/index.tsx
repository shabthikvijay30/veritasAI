import { createBrowserRouter, type RouteObject } from 'react-router-dom'
import AppLayout from '../components/layout/AppLayout'
import About from '../pages/About'
import Dashboard from '../pages/Dashboard'
import History from '../pages/History'
import Investigation from '../pages/Investigation'
import NewInvestigation from '../pages/NewInvestigation'
import NotFound from '../pages/NotFound'
import Settings from '../pages/Settings'

export const routes: RouteObject[] = [
  {
    path: '/',
    element: <AppLayout />,
    children: [
      { index: true, element: <Dashboard /> },
      { path: 'dashboard', element: <Dashboard /> },
      { path: 'new-investigation', element: <NewInvestigation /> },
      { path: 'investigation/:id', element: <Investigation /> },
      { path: 'history', element: <History /> },
      { path: 'settings', element: <Settings /> },
      { path: 'about', element: <About /> },
      { path: '*', element: <NotFound /> },
    ],
  },
]

export const router = createBrowserRouter(routes)

export default router
