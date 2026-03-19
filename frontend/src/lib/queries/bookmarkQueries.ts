import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { apiFetch } from "../api";
import type { Bookmark } from "../../types/bookmark";

export function useBookmarks() {
  return useQuery({
    queryKey: ["bookmarks"],
    queryFn: () => apiFetch<Bookmark[]>("/bookmarks"),
  });
}

export function useCreateBookmark() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ name, view_state }: { name: string; view_state: Record<string, unknown> }) =>
      apiFetch<Bookmark>("/bookmarks", {
        method: "POST",
        body: JSON.stringify({ name, view_state }),
      }),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["bookmarks"] });
    },
  });
}

export function useDeleteBookmark() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (bookmarkId: string) =>
      apiFetch<void>(`/bookmarks/${encodeURIComponent(bookmarkId)}`, {
        method: "DELETE",
      }),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["bookmarks"] });
    },
  });
}
