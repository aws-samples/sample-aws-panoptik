import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { apiFetch } from "../api";
import type { Annotation } from "../../types/annotation";

export function useAnnotations(resourceId: string) {
  return useQuery({
    queryKey: ["annotations", resourceId],
    queryFn: () =>
      apiFetch<Annotation[]>(`/resources/annotations?resource_id=${encodeURIComponent(resourceId)}`),
    enabled: !!resourceId,
  });
}

export function useCreateAnnotation(resourceId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (text: string) =>
      apiFetch<Annotation>(`/resources/annotations?resource_id=${encodeURIComponent(resourceId)}`, {
        method: "POST",
        body: JSON.stringify({ text }),
      }),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["annotations", resourceId] });
    },
  });
}

export function useUpdateAnnotation(resourceId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ annotationId, text }: { annotationId: string; text: string }) =>
      apiFetch<Annotation>(`/annotations/${encodeURIComponent(annotationId)}`, {
        method: "PUT",
        body: JSON.stringify({ text }),
      }),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["annotations", resourceId] });
    },
  });
}

export function useDeleteAnnotation(resourceId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (annotationId: string) =>
      apiFetch<void>(`/annotations/${encodeURIComponent(annotationId)}`, {
        method: "DELETE",
      }),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["annotations", resourceId] });
    },
  });
}
