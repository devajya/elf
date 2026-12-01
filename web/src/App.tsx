import { useEffect, useState } from "react";
import { parseHash, type Route } from "./route";
import Calendar from "./components/Calendar";
import Snow from "./components/Snow";
import Lights from "./components/Lights";
import DayView from "./components/DayView";

function useRoute(): Route {
  const [route, setRoute] = useState(() => parseHash(window.location.hash));
  useEffect(() => {
    const onChange = () => setRoute(parseHash(window.location.hash));
    window.addEventListener("hashchange", onChange);
    return () => window.removeEventListener("hashchange", onChange);
  }, []);
  return route;
}

export default function App() {
  const route = useRoute();
  return (
    <>
      <Snow />
      <Lights />
      {route.page === "calendar" && <Calendar />}
      {route.page === "day" && <DayView key={route.day} day={route.day} part={route.part} />}
    </>
  );
}
