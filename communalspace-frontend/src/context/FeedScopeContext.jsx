import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
} from "react";
import { getCommunities } from "../api/communities";
import { getCurrentUser } from "../api/accounts";
import { readStoredScope, writeStoredScope } from "../utils/feedScopeStorage";

const FeedScopeContext = createContext(null);

export function FeedScopeProvider({ children }) {
  const [communities, setCommunities] = useState([]);
  const [myCommunityId, setMyCommunityId] = useState(null);
  const [scope, setScopeState] = useState(null);
  const [ready, setReady] = useState(false);

  useEffect(() => {
    let ignore = false;

    async function init() {
      try {
        const [list, me] = await Promise.all([
          getCommunities(),
          getCurrentUser(),
        ]);
        if (ignore) return;

        const stored = readStoredScope();
        const storedIsValid =
          stored === "everyone" || list.some((c) => c.id === stored);

        setCommunities(list);
        setMyCommunityId(me.community ?? null);
        setScopeState(storedIsValid ? stored : (me.community ?? "everyone"));
      } catch {
        if (ignore) return;
        setScopeState("everyone"); // degrade gracefully, feed still loads
      } finally {
        if (!ignore) setReady(true);
      }
    }

    init();
    return () => {
      ignore = true;
    };
  }, []);

  const setScope = useCallback((next) => {
    setScopeState(next);
    writeStoredScope(next);
  }, []);

  const value = useMemo(
    () => ({ scope, setScope, communities, myCommunityId, ready }),
    [scope, setScope, communities, myCommunityId, ready],
  );

  return (
    <FeedScopeContext.Provider value={value}>
      {children}
    </FeedScopeContext.Provider>
  );
}

// eslint-disable-next-line react-refresh/only-export-components
export function useFeedScope() {
  return useContext(FeedScopeContext);
}
