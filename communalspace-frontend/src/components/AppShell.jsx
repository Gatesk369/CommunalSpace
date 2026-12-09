import { Outlet } from "react-router-dom";
import Navbar1 from "./Navbar1";
import Sidebar from "./Sidebar";
import { FeedScopeProvider } from "../context/FeedScopeContext";
import { NotificationsProvider } from "../context/NotificationsContext";

export default function AppShell() {
  return (
    <FeedScopeProvider>
      <NotificationsProvider>
        <div className="bg-cs-bg min-h-screen">
          <Sidebar />
          <Navbar1 />
          <main className="pt-20 pl-118">
            <Outlet />
          </main>
        </div>
      </NotificationsProvider>
    </FeedScopeProvider>
  );
}
