import { useGlucoseStore } from "@/store";
import { glucoseAPI } from "@/lib/api";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";

export function useGlucose() {
  const { setLatestGlucose, setHistory, latestGlucose, latestAlert, history, targetMin, targetMax } = useGlucoseStore();
  const queryClient = useQueryClient();

  const historyQuery = useQuery({
    queryKey: ["glucose-history"],
    queryFn: async () => {
      const { data } = await glucoseAPI.history(100);
      const items = data.items as unknown as Array<{ effective_datetime: string; value: number; alert_level: string | null; meal_context: string | null }>;
      const formatted = items.map((item) => ({
        datetime: item.effective_datetime,
        value: item.value,
        alert: item.alert_level || "normal",
        meal_context: item.meal_context || null,
      }));
      setHistory(formatted);
      if (formatted.length > 0) {
        setLatestGlucose(formatted[0].value, formatted[0].alert);
      }
      return data;
    },
    enabled: latestGlucose === null,
    staleTime: 30000,
  });

  const alertQuery = useQuery({
    queryKey: ["glucose-alert"],
    queryFn: async () => {
      const response = await glucoseAPI.latestAlert();
      const data = response.data;
      if (data?.value) {
        setLatestGlucose(data.value, data.level);
      }
      return data;
    },
    enabled: latestGlucose === null,
    staleTime: 60000,
  });

  const trendsQuery = useQuery({
    queryKey: ["glucose-trends"],
    queryFn: async () => {
      const response = await glucoseAPI.trends(7);
      return response.data;
    },
    staleTime: 120000,
  });

  const createMutation = useMutation({
    mutationFn: (payload: { value: number; effective_datetime: string; meal_context?: string }) =>
      glucoseAPI.add({ value: payload.value, effective_datetime: payload.effective_datetime, meal_context: payload.meal_context }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["glucose-history"] });
      queryClient.invalidateQueries({ queryKey: ["glucose-alert"] });
      queryClient.invalidateQueries({ queryKey: ["glucose-trends"] });
    },
  });

  const addReading = async (value: number, mealContext?: string) => {
    const now = new Date().toISOString();
    return createMutation.mutateAsync({
      value,
      effective_datetime: now,
      meal_context: mealContext,
    });
  };

  return {
    latestGlucose,
    latestAlert,
    history,
    historyData: historyQuery.data,
    historyLoading: historyQuery.isLoading,
    historyError: historyQuery.error,
    trendsData: trendsQuery.data,
    trendsLoading: trendsQuery.isLoading,
    addReading,
    isAdding: createMutation.isPending,
    refresh: () => {
      queryClient.invalidateQueries({ queryKey: ["glucose-history"] });
      queryClient.invalidateQueries({ queryKey: ["glucose-alert"] });
    },
    targetMin,
    targetMax,
  };
}