import { useMutation } from "@tanstack/react-query";
import { apiFetch } from "../api";
import type { SearchResult } from "../../types/search";

export function useSearch() {
  return useMutation({
    mutationFn: async (query: string): Promise<SearchResult> => {
      return apiFetch<SearchResult>("/search", {
        method: "POST",
        body: JSON.stringify({ query }),
      });
    },
  });
}
