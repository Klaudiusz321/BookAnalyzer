"use client";

import { useEffect, useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import {
  BookOpen,
  FileText,
  Zap,
  Trash2,
  Clock,
  CheckCircle2,
  AlertCircle,
  Loader2,
} from "lucide-react";

interface Activity {
  id: string;
  action: string;
  target: string | null;
  details: any;
  status: string;
  created_at: string;
  book_title?: string;
  user_id: string;
}

interface Props {
  className?: string;
}

export default function RecentActivitiesTable({ className = "" }: Props) {
  const [activities, setActivities] = useState<Activity[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    console.log("RecentActivitiesTable mounted, fetching activities...");
    fetchActivities();

    // Poll every 5 seconds instead of Supabase realtime
    const interval = setInterval(() => {
      fetchActivities();
    }, 5000);

    return () => {
      clearInterval(interval);
    };
  }, []);

  const fetchActivities = async () => {
    try {
      setLoading(true);
      setError(null);

      const userId = localStorage.getItem("AUTH_USER_ID");
      if (!userId) {
        console.warn("No active session");
        setActivities([]);
        setLoading(false);
        return;
      }

      console.log("Fetching activities for user:", userId);

      const res = await fetch(`/api/db/activities?user_id=${userId}&limit=20`);
      if (!res.ok) throw new Error(await res.text());
      const data = await res.json();

      console.log("Activities loaded:", data?.length || 0, data);
      setActivities(data || []);
    } catch (err: any) {
      console.error("Error fetching activities:", err);
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const getActivityIcon = (action: string) => {
    switch (action) {
      case "book_uploaded":
        return <BookOpen className="w-5 h-5" />;
      case "summary_generated":
        return <FileText className="w-5 h-5" />;
      case "flashcards_generated":
        return <Zap className="w-5 h-5" />;
      case "book_deleted":
        return <Trash2 className="w-5 h-5" />;
      case "book_processing_completed":
        return <CheckCircle2 className="w-5 h-5" />;
      default:
        return <Clock className="w-5 h-5" />;
    }
  };

  const getActivityText = (activity: Activity) => {
    const title = activity.details?.title || activity.book_title || "Unknown";
    switch (activity.action) {
      case "book_uploaded":
        return `Uploaded "${title}"`;
      case "summary_generated":
        return `Generated summary for "${title}"`;
      case "book_processing_completed":
        return `Finished processing "${title}"`;
      case "flashcards_generated":
        return `Generated flashcards for "${title}"`;
      case "book_deleted":
        return `Deleted "${title}"`;
      default:
        return activity.action;
    }
  };

  const getStatusBadge = (status: string) => {
    switch (status) {
      case "completed":
        return (
          <span className="inline-flex items-center gap-1 px-2 py-1 rounded-full bg-green-400/20 border border-green-400/30 text-green-300 text-xs font-semibold">
            <CheckCircle2 className="w-3 h-3" />
            Success
          </span>
        );
      case "error":
        return (
          <span className="inline-flex items-center gap-1 px-2 py-1 rounded-full bg-red-400/20 border border-red-400/30 text-red-300 text-xs font-semibold">
            <AlertCircle className="w-3 h-3" />
            Error
          </span>
        );
      case "processing":
        return (
          <span className="inline-flex items-center gap-1 px-2 py-1 rounded-full bg-yellow-400/20 border border-yellow-400/30 text-yellow-300 text-xs font-semibold">
            <Loader2 className="w-3 h-3 animate-spin" />
            Processing
          </span>
        );
      default:
        return null;
    }
  };

  const formatTime = (timestamp: string) => {
    const date = new Date(timestamp);
    const now = new Date();
    const diff = now.getTime() - date.getTime();
    const minutes = Math.floor(diff / 60000);
    const hours = Math.floor(minutes / 60);
    const days = Math.floor(hours / 24);

    if (minutes < 1) return "Just now";
    if (minutes < 60) return `${minutes}m ago`;
    if (hours < 24) return `${hours}h ago`;
    if (days < 7) return `${days}d ago`;
    return date.toLocaleDateString();
  };

  if (loading) {
    return (
      <div className={`${className} rounded-3xl border border-white/15 bg-gradient-to-br from-white/10 via-white/5 to-yellow-400/5 backdrop-blur-xl p-8`}>
        <div className="flex items-center justify-center h-64">
          <Loader2 className="w-8 h-8 text-yellow-400 animate-spin" />
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className={`${className} rounded-3xl border border-red-400/30 bg-red-400/10 backdrop-blur-xl p-8`}>
        <div className="flex items-center gap-3 text-red-300">
          <AlertCircle className="w-6 h-6" />
          <p>Failed to load activities: {error}</p>
        </div>
      </div>
    );
  }

  return (
    <div className={className}>
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.5 }}
        className="rounded-3xl border border-white/15 bg-gradient-to-br from-white/10 via-white/5 to-yellow-400/5 backdrop-blur-xl p-8"
      >
        {/* Header */}
        <div className="mb-6">
          <h2 className="text-2xl md:text-3xl font-bold bg-gradient-to-r from-white via-yellow-200 to-yellow-400 bg-clip-text text-transparent">
            Recent Activity
          </h2>
          <p className="text-white/60 mt-2">Track your document processing history</p>
        </div>

        {/* Activities List */}
        {activities.length === 0 ? (
          <div className="text-center py-12">
            <Clock className="w-12 h-12 text-white/30 mx-auto mb-4" />
            <p className="text-white/60">No recent activities</p>
            <p className="text-white/40 text-sm mt-1">Upload a document to get started</p>
          </div>
        ) : (
          <div className="space-y-3">
            <AnimatePresence>
              {activities.map((activity, index) => (
                <motion.div
                  key={activity.id}
                  initial={{ opacity: 0, x: -20 }}
                  animate={{ opacity: 1, x: 0 }}
                  exit={{ opacity: 0, x: 20 }}
                  transition={{ duration: 0.3, delay: index * 0.05 }}
                  className="group relative"
                >
                  {/* Glow effect */}
                  <div className="absolute inset-0 bg-gradient-to-r from-yellow-400/10 to-yellow-600/10 rounded-2xl blur-lg opacity-0 group-hover:opacity-100 transition-opacity duration-300" />
                  
                  {/* Card */}
                  <div className="relative flex items-center gap-4 p-4 rounded-2xl border border-white/10 bg-white/5 hover:bg-white/10 hover:border-yellow-400/30 transition-all duration-300">
                    {/* Icon */}
                    <div className="flex-shrink-0 w-12 h-12 rounded-xl bg-gradient-to-br from-yellow-400/20 to-yellow-600/20 border border-yellow-400/30 flex items-center justify-center text-yellow-400">
                      {getActivityIcon(activity.action)}
                    </div>

                    {/* Content */}
                    <div className="flex-1 min-w-0">
                      <p className="text-white font-medium truncate">
                        {getActivityText(activity)}
                      </p>
                      <p className="text-white/50 text-sm mt-1">
                        {formatTime(activity.created_at)}
                      </p>
                    </div>

                    {/* Status Badge */}
                    <div className="flex-shrink-0">
                      {getStatusBadge(activity.status)}
                    </div>
                  </div>
                </motion.div>
              ))}
            </AnimatePresence>
          </div>
        )}
      </motion.div>
    </div>
  );
}