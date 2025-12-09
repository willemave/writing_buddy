import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { WritingPage } from "@/pages/WritingPage";

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      retry: 1,
      staleTime: 30000,
    },
  },
});

function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <WritingPage />
    </QueryClientProvider>
  );
}

export default App;
