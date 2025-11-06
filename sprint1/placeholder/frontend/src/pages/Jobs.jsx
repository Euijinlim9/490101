import { useEffect, useMemo, useState } from "react";
import { DragDropContext, Droppable, Draggable } from "@hello-pangea/dnd";
import Modal from "../Modal";
import JobForm from "./JobForm";
import JobsEdit from "./JobsEdit";
import Calendar from "react-calendar";
import "react-calendar/dist/Calendar.css";
import { DndContext, useDraggable, useDroppable } from "@dnd-kit/core";

const STAGES = ["Interested", "Applied", "Phone Screen", "Interview", "Offer", "Rejected"];

const STAGE_COLORS = {
  Interested: "bg-blue-100 border-blue-400",
  Applied: "bg-indigo-100 border-indigo-400",
  "Phone Screen": "bg-amber-100 border-amber-400",
  Interview: "bg-green-100 border-green-400",
  Offer: "bg-cyan-100 border-cyan-400",
  Rejected: "bg-rose-100 border-rose-400",
};
const deadlineInfo = (application_deadline) => {
  if (!application_deadline) return { label: "No deadline", color: "bg-gray-300 text-gray-700" };
  const today = new Date();
  const d = new Date(application_deadline);
  const days = Math.floor((d - today) / (1000*60*60*24));
  let color = "bg-gray-300 text-gray-700";
  if (days >= 14) color = "bg-green-100 text-green-800";
  else if (days >= 7) color = "bg-yellow-100 text-yellow-800";
  else if (days >= 0) color = "bg-red-100 text-red-800";
  else color = "bg-gray-200 text-gray-600";
  const label = days < 0 ? `Overdue by ${Math.abs(days)}d` : `${days}d left`;
  return { label, color, days };
};



function JobCard({
  job,
  index,
  selectedJobs,
  toggleJobSelection,
  setSelectedJob,
  setIsEditModalOpen,
  setDeleteJobModal,
  getDaysInStage,
  highlight,
}) {
  const [isExpanded, setIsExpanded] = useState(false);

const daysUntilLocal = (iso) => {
  if (!iso) return null;

  // Parse date only (YYYY-MM-DD) safely
  const parts = iso.split("T")[0].split("-");
  if (parts.length < 3) return null;
  const y = parseInt(parts[0]);
  const m = parseInt(parts[1]) - 1;
  const d = parseInt(parts[2]);

  // Construct *local midnight* date (not UTC)
  const target = new Date(y, m, d);
  const today = new Date();
  const localToday = new Date(
    today.getFullYear(),
    today.getMonth(),
    today.getDate()
  );

  const MS_PER_DAY = 86400000;
  return Math.round((target - localToday) / MS_PER_DAY);
};

const deadlineInfo = (application_deadline) => {
  const days = daysUntilLocal(application_deadline);
  if (days === null)
    return { label: "No deadline", color: "bg-gray-300 text-gray-700", days: null };

  let color = "bg-gray-300 text-gray-700";
  if (days >= 14) color = "bg-green-100 text-green-800";
  else if (days >= 7) color = "bg-yellow-100 text-yellow-800";
  else if (days >= 0) color = "bg-red-100 text-red-800";
  else color = "bg-gray-200 text-gray-600";

  const abs = Math.abs(days);
  const label = days < 0 ? `Overdue by ${abs}d` : `${days}d left`;
  return { label, color, days };
};

  return (
    <Draggable key={job.id} draggableId={job.id.toString()} index={index}>
      {(provided, snapshot) => (
        <div
          ref={provided.innerRef}
          {...provided.draggableProps}
          {...provided.dragHandleProps}
          className={`mb-2 p-3 bg-white rounded shadow-sm flex flex-col ${
            snapshot.isDragging ? "bg-gray-200" : ""
          }`}
        >
          <div className="flex justify-between items-center">
            <div className="flex items-center gap-2">
              <input
                type="checkbox"
                checked={selectedJobs.includes(job.id)}
                onChange={() => toggleJobSelection(job.id)}
              />
              <div>
                <span
                  className="font-medium text-base"
                  dangerouslySetInnerHTML={{
                    __html: highlight(job.job_title || "Untitled Role"),
                  }}
                />
                <p className="text-sm text-gray-600">{job.company_name}</p>
                <p className="text-xs text-gray-500 italic">
                  {getDaysInStage(job)} in this stage
                </p>
              </div>
            </div>

            <div className="flex gap-2 items-center">
              {/* deadline badge (uses corrected math) */}
              <span
                className={`px-2 py-0.5 text-xs rounded-full ${deadlineInfo(
                  job.application_deadline
                ).color}`}
              >
                {deadlineInfo(job.application_deadline).label}
              </span>

              {/* existing buttons */}
              <button
                className="text-xs text-gray-500 hover:underline"
                onClick={() => setIsExpanded((prev) => !prev)}
              >
                {isExpanded ? "Hide Details" : "Show Details"}
              </button>
              <button
                className="text-blue-600 text-xs hover:underline"
                onClick={() => {
                  setSelectedJob(job);
                  setIsEditModalOpen(true);
                }}
              >
                Edit
              </button>
              <button
                className="text-red-600 text-xs hover:underline"
                onClick={() => setDeleteJobModal(job)}
              >
                Delete
              </button>
            </div>
          </div>

          {isExpanded && (
            <div className="mt-2 text-sm text-gray-700 space-y-1">
              {job.location && (
                <p>
                  <strong>Location:</strong> {job.location}
                </p>
              )}
              {(job.salary_min || job.salary_max) && (
                <p>
                  <strong>Salary:</strong> {job.salary_min || ""} -{" "}
                  {job.salary_max || ""}
                </p>
              )}
              {job.job_url && (
                <p>
                  <strong>Job URL:</strong>{" "}
                  <a
                    href={job.job_url}
                    target="_blank"
                    rel="noreferrer"
                    className="text-blue-500 underline"
                  >
                    Link
                  </a>
                </p>
              )}
              {job.application_deadline && (
                <p>
                  <strong>Application Deadline:</strong>{" "}
                  {job.application_deadline}
                </p>
              )}
              {job.industry && (
                <p>
                  <strong>Industry:</strong> {job.industry}
                </p>
              )}
              {job.job_type && (
                <p>
                  <strong>Job Type:</strong> {job.job_type}
                </p>
              )}
              {job.job_description && (
                <p>
                  <strong>Description:</strong> {job.job_description}
                </p>
              )}
              {job.contact_name && (
                <p>
                  <strong>Contact:</strong> {job.contact_name}
                </p>
              )}
              {job.contact_role && (
                <p>
                  <strong>Role:</strong> {job.contact_role}
                </p>
              )}
              {job.contact_email && (
                <p>
                  <strong>Email:</strong> {job.contact_email}
                </p>
              )}
              {job.contact_phone && (
                <p>
                  <strong>Phone:</strong> {job.contact_phone}
                </p>
              )}
              {job.salary_notes && (
                <p>
                  <strong>Salary Notes:</strong> {job.salary_notes}
                </p>
              )}
              {job.interview_notes && (
                <p>
                  <strong>Interview Notes:</strong> {job.interview_notes}
                </p>
              )}
            </div>
          )}
        </div>
      )}
    </Draggable>
  );
}


export default function Jobs() {
  const [jobs, setJobs] = useState([]);
  const [selectedJobs, setSelectedJobs] = useState([]);
  const [isAddModalOpen, setIsAddModalOpen] = useState(false);
  const [isEditModalOpen, setIsEditModalOpen] = useState(false);
  const [selectedJob, setSelectedJob] = useState(null);
  const [deleteJobModal, setDeleteJobModal] = useState(null);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [deadlines, setDeadlines] = useState([]);
  const [newBulkDeadline, setNewBulkDeadline] = useState("");

const handleBulkDeadlineUpdate = async () => {
  if (!newBulkDeadline) {
    alert("Please choose a date first.");
    return;
  }
  if (selectedJobs.length === 0) {
    alert("No jobs selected.");
    return;
  }

  const token = await authToken();
  if (!token) {
    alert("Not authorized.");
    return;
  }

  try {
    const results = await Promise.all(
      selectedJobs.map(async (id) => {
        const body = new FormData();
        const localDate = new Date(`${newBulkDeadline}T00:00:00`);
        localDate.setDate(localDate.getDate() + 1); // 👈 adds one day to fix timezone shift
        body.append("application_deadline", localDate.toISOString().split("T")[0]);
        const res = await fetch(`http://127.0.0.1:8000/api/users/me/jobs/${id}`, {
          method: "PUT", // same as your JobsEdit
          headers: { Authorization: `Bearer ${token}` },
          body,
        });

        if (!res.ok) {
          console.error(`❌ Failed for job ${id}`);
          return false;
        }
        return true;
      })
    );

    const successCount = results.filter(Boolean).length;
    setMessage(`✅ Successfully updated ${successCount} job(s).`);
    setTimeout(() => setMessage(""), 2500);
    await fetchJobs();
    setSelectedJobs([]);
    setNewBulkDeadline("");
  } catch (err) {
    console.error("Bulk deadline update error:", err);
    alert("Something went wrong while updating deadlines.");
  }
};



  // ✅ Load filters from localStorage
  const [filters, setFilters] = useState(() => {
    const saved = localStorage.getItem("jobFilters");
    return saved
      ? JSON.parse(saved)
      : {
          search: "",
          industry: "",
          location: "",
          salary_min: "",
          salary_max: "",
          deadline_start: "",
          deadline_end: "",
          status: "",
        };
  });

  // ✅ Save filters to localStorage whenever they change
  useEffect(() => {
    localStorage.setItem("jobFilters", JSON.stringify(filters));
  }, [filters]);

  const authToken = async () => {
    const auth = JSON.parse(localStorage.getItem("auth") || "null");
    return auth?.token || null;
  };

  useEffect(() => {
    fetchJobs();
    fetchDeadlines();   
  }, []);

  const fetchJobs = async () => {
    try {
      const token = await authToken();
      if (!token) throw new Error("Not authorized");

      const res = await fetch("http://127.0.0.1:8000/api/users/me/jobs", {
        headers: { Authorization: `Bearer ${token}` },
      });

      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Failed to fetch jobs");

      const jobsArray = (data.data || []).map((j) => ({
        ...j,
        status: STAGES.includes(j.status) ? j.status : "Interested",
      }));

      setJobs(jobsArray);
    } catch (e) {
      setError(e.message || "Failed to fetch jobs");
    }
  };
  const fetchDeadlines = async () => {
  try {
    const auth = JSON.parse(localStorage.getItem("auth") || "null");
    const token = auth?.token;
    if (!token) return;

    const res = await fetch("http://127.0.0.1:8000/api/users/me/deadlines?limit=5", {
      headers: { Authorization: `Bearer ${token}` },
    });
    const body = await res.json();

    // handle either {success:true,data:[...]} or {data:[...]}
    const list = body?.data || body?.results || [];
    if (Array.isArray(list)) setDeadlines(list);
  } catch (err) {
    console.error("Failed to load deadlines:", err);
  }
};


  const highlight = (text) => {
    if (!filters.search) return text;
    const regex = new RegExp(`(${filters.search})`, "gi");
    return text.replace(regex, "<mark>$1</mark>");
  };

  const grouped = useMemo(() => {
    const g = Object.fromEntries(STAGES.map((s) => [s, []]));
    for (const j of jobs) {
      const stage = STAGES.includes(j.status) ? j.status : "Interested";
      const matches =
        (!filters.search ||
          j.job_title?.toLowerCase().includes(filters.search.toLowerCase()) ||
          j.company_name?.toLowerCase().includes(filters.search.toLowerCase()) ||
          j.job_description?.toLowerCase().includes(filters.search.toLowerCase())) &&
        (!filters.industry ||
          j.industry?.toLowerCase().includes(filters.industry.toLowerCase())) &&
        (!filters.location ||
          j.location?.toLowerCase().includes(filters.location.toLowerCase())) &&
        (!filters.salary_min || j.salary_min >= Number(filters.salary_min)) &&
        (!filters.salary_max || j.salary_max <= Number(filters.salary_max)) &&
        (!filters.deadline_start ||
          new Date(j.application_deadline) >= new Date(filters.deadline_start)) &&
        (!filters.deadline_end ||
          new Date(j.application_deadline) <= new Date(filters.deadline_end)) &&
        (!filters.status || j.status === filters.status);

      if (matches) g[stage].push(j);
    }
    return g;
  }, [jobs, filters]);

  const calendarJobs = useMemo(() => {
  return jobs
    .filter((j) => j.application_deadline)
    .map((j) => ({
      date: new Date((j.application_deadline || "").split("T")[0]),
      title: j.job_title,
      company: j.company_name,
    }));
}, [jobs]);

const tileContent = ({ date, view }) => {
  if (view !== "month") return null;

  // find all jobs that match this calendar date
  const jobsOnDate = calendarJobs.filter(
    (job) => job.date.toDateString() === date.toDateString()
  );

  if (jobsOnDate.length === 0) return null;

  return (
    <div className="mt-1 flex flex-col items-center space-y-0.5 px-1">
      {jobsOnDate.map((job, idx) => (
        <div
          key={idx}
          className="text-[9px] leading-tight text-center bg-blue-100 text-blue-800 rounded px-1 py-0.5 truncate w-full hover:bg-blue-200 transition"
          title={`${job.title} @ ${job.company}`}
        >
          {job.title} @ {job.company}
        </div>
      ))}
    </div>
  );
};


  const handleDelete = async () => {
    if (!deleteJobModal) return;
    try {
      const token = await authToken();
      const res = await fetch(
        `http://127.0.0.1:8000/api/users/me/jobs/${deleteJobModal.id}`,
        {
          method: "DELETE",
          headers: { Authorization: `Bearer ${token}` },
        }
      );
      if (!res.ok) throw new Error("Failed to delete job");
      setJobs((prev) => prev.filter((j) => j.id !== deleteJobModal.id));
      setMessage("Job deleted successfully.");
      setTimeout(() => setMessage(""), 2000);
    } catch (err) {
      setError(err.message || "Failed to delete job");
    } finally {
      setDeleteJobModal(null);
    }
  };

  const getDaysInStage = (job) => {
    const ref = job.updated_at || job.created_at;
    if (!ref) return "N/A";
    const diff = (Date.now() - new Date(ref)) / (1000 * 60 * 60 * 24);
    return `${Math.floor(diff)} days`;
  };

  // ✅ drag persistence
  const handleDragEnd = async (result) => {
    if (!result.destination) return;
    const { draggableId, destination, source } = result;
    const newStatus = destination.droppableId;

    if (
      source.droppableId === destination.droppableId &&
      source.index === destination.index
    )
      return;

    const originalJobs = [...jobs];
    setJobs((prev) =>
      prev.map((j) => (j.id === draggableId ? { ...j, status: newStatus } : j))
    );

    try {
      const token = await authToken();
      const res = await fetch(
        `http://127.0.0.1:8000/api/users/me/jobs/${draggableId}/reorder`,
        {
          method: "PUT",
          headers: {
            Authorization: `Bearer ${token}`,
            "Content-Type": "application/json",
          },
          body: JSON.stringify({
            status: newStatus,
            order_index: destination.index,
          }),
        }
      );
      const data = await res.json();
      if (!res.ok)
        throw new Error(data.detail || data.message || "Failed to update job");
    } catch (err) {
      console.error("Reorder failed:", err);
      setJobs(originalJobs);
      setError("Failed to update job order.");
      setTimeout(() => setError(""), 2500);
    }
  };

return (
  <div className="max-w-6xl mx-auto mt-8 px-3">

{/* Next 5 Upcoming Applications */}
<div className="bg-white border rounded-xl p-4 shadow-sm mb-6">
  <h2 className="text-xl font-semibold mb-3 text-gray-800">
    Next 5 Upcoming Applications
  </h2>
  {jobs && jobs.length > 0 ? (
    (() => {
      const upcoming = jobs
        .filter((j) => j.application_deadline)
        .map((j) => ({
          ...j,
          days_remaining: Math.ceil(
            (new Date(j.application_deadline) - new Date()) / (1000 * 60 * 60 * 24)
          ),
        }))
        .sort((a, b) => new Date(a.application_deadline) - new Date(b.application_deadline))
        .slice(0, 5);

      if (upcoming.length === 0)
        return <p className="text-gray-500 text-sm">No upcoming deadlines found.</p>;

      return (
        <ul className="space-y-2 text-sm">
          {upcoming.map((d) => {
            let colorClass = "text-gray-600";
            if (d.days_remaining < 0) colorClass = "text-red-600 font-medium";
            else if (d.days_remaining <= 3) colorClass = "text-orange-500 font-medium";
            else colorClass = "text-green-600 font-medium";

            return (
              <li key={d.id} className="flex justify-between items-center">
                <span>
                  <strong>{d.job_title}</strong> @ {d.company_name}
                </span>
                <span className={colorClass}>
                  {d.days_remaining < 0
                    ? `Overdue by ${-d.days_remaining}d`
                    : d.days_remaining === 0
                    ? "Today"
                    : `${d.days_remaining}d left`}
                </span>
              </li>
            );
          })}
        </ul>
      );
    })()
  ) : (
    <p className="text-gray-500 text-sm">No upcoming deadlines found.</p>
  )}
</div>






{/* Job Application Calendar */}
<div className="bg-white border rounded-xl p-4 shadow-sm mb-8">
  <h2 className="text-xl font-semibold mb-3 text-gray-800">
    Job Application Calendar
  </h2>
  <div className="w-full">
    <Calendar
      className="w-full text-center border-0"
      tileContent={tileContent}
      onClickDay={(value) => {
        const jobsOnDate = calendarJobs.filter(
          (j) => j.date.toDateString() === value.toDateString()
        );
        if (jobsOnDate.length > 0)
          alert(
            jobsOnDate.map((j) => `${j.title} @ ${j.company}`).join("\n")
          );
      }}
    />
  </div>

  <style jsx>{`
    /* Force React-Calendar full width */
    .react-calendar {
      width: 100% !important;
      max-width: 100% !important;
      border: none !important;
      font-size: 0.95rem;
    }

    .react-calendar__month-view {
      width: 100% !important;
    }

    .react-calendar__tile {
      width: 14.28% !important; /* each day fills its column evenly */
      padding: 0.75rem 0 !important;
    }
  `}</style>
</div>

{/* Bulk Deadline Manager */}
<div className="bg-white border rounded-xl p-4 shadow-sm mb-6">
    <h2 className="text-xl font-semibold mb-3 text-gray-800">
      Bulk Update Deadlines ({selectedJobs.length} selected)
    </h2>

    <div className="flex items-center gap-3">
      <input
        type="date"
        id="bulkDeadline"
        className="border rounded-md px-3 py-1.5 text-sm"
        value={newBulkDeadline}
        onChange={(e) => setNewBulkDeadline(e.target.value)}
      />
      <button
        onClick={handleBulkDeadlineUpdate}
        className="bg-blue-600 text-white px-4 py-2 text-sm rounded-md shadow hover:bg-blue-700"
      >
        Update All
      </button>
      <button
        onClick={() => setSelectedJobs([])}
        className="border px-3 py-2 text-sm rounded-md hover:bg-gray-50"
      >
        Clear Selection
      </button>
    </div>
  </div>


    {/* Header */}
    <div className="flex justify-between items-center mb-5">
      <h2 className="text-2xl font-bold">My Job Applications</h2>
      <button
        onClick={() => setIsAddModalOpen(true)}
        className="bg-blue-600 text-white px-4 py-2 text-sm rounded-md shadow hover:bg-blue-700"
      >
        + Add Job
      </button>
    </div>

    {/* Filters */}
    <div className="bg-white border rounded-xl p-4 shadow-sm mb-6">
      <h3 className="text-lg font-semibold mb-3 text-gray-800">Search & Filters</h3>

      <div className="grid md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-3">
        <input
          type="text"
          placeholder="Search by title, company, or keyword"
          value={filters.search}
          onChange={(e) => setFilters({ ...filters, search: e.target.value })}
          className="border rounded-md px-3 py-1.5 text-sm w-full truncate"
        />
        <input
          type="text"
          placeholder="Industry (e.g. Finance, Tech)"
          value={filters.industry}
          onChange={(e) => setFilters({ ...filters, industry: e.target.value })}
          className="border rounded-md px-3 py-1.5 text-sm w-full truncate"
        />
        <input
          type="text"
          placeholder="Location (e.g. New York)"
          value={filters.location}
          onChange={(e) => setFilters({ ...filters, location: e.target.value })}
          className="border rounded-md px-3 py-1.5 text-sm w-full truncate"
        />

        <select
          value={filters.status}
          onChange={(e) => setFilters({ ...filters, status: e.target.value })}
          className="border rounded-md px-3 py-1.5 text-sm w-full"
        >
          <option value="">All Statuses</option>
          {STAGES.map((s) => (
            <option key={s} value={s}>
              {s}
            </option>
          ))}
        </select>

        <div className="flex gap-2">
          <input
            type="number"
            placeholder="Min Salary"
            value={filters.salary_min}
            onChange={(e) => setFilters({ ...filters, salary_min: e.target.value })}
            className="border rounded-md px-3 py-1.5 text-sm w-1/2"
          />
          <input
            type="number"
            placeholder="Max Salary"
            value={filters.salary_max}
            onChange={(e) => setFilters({ ...filters, salary_max: e.target.value })}
            className="border rounded-md px-3 py-1.5 text-sm w-1/2"
          />
        </div>

        <input
          type="date"
          value={filters.deadline_start}
          onChange={(e) => setFilters({ ...filters, deadline_start: e.target.value })}
          className="border rounded-md px-3 py-1.5 text-sm w-full"
        />
        <input
          type="date"
          value={filters.deadline_end}
          onChange={(e) => setFilters({ ...filters, deadline_end: e.target.value })}
          className="border rounded-md px-3 py-1.5 text-sm w-full"
        />
      </div>

      <div className="flex justify-end mt-4">
        <button
          onClick={() => {
            const cleared = {
              search: "",
              industry: "",
              location: "",
              salary_min: "",
              salary_max: "",
              deadline_start: "",
              deadline_end: "",
              status: "",
            };
            setFilters(cleared);
            localStorage.removeItem("jobFilters");
          }}
          className="border px-4 py-1.5 text-sm rounded-md hover:bg-gray-50"
        >
          Clear All
        </button>
      </div>
    </div>

    {/* Kanban Section */}
    <DragDropContext onDragEnd={handleDragEnd}>
      {STAGES.filter((s) => !filters.status || s === filters.status).map((stage) => (
        <div key={stage} className="mb-6">
          <h3 className="text-lg font-semibold mb-2">
            {stage} ({grouped[stage]?.length || 0})
          </h3>
          <Droppable droppableId={stage}>
            {(provided) => (
              <div
                {...provided.droppableProps}
                ref={provided.innerRef}
                className={`rounded border p-3 min-h-[60px] ${STAGE_COLORS[stage]}`}
              >
                {grouped[stage]?.map((job, index) => (
                  <JobCard
                    key={job.id}
                    job={job}
                    index={index}
                    selectedJobs={selectedJobs}
                    toggleJobSelection={(id) =>
                      setSelectedJobs((prev) =>
                        prev.includes(id) ? prev.filter((j) => j !== id) : [...prev, id]
                      )
                    }    
                    setSelectedJob={setSelectedJob}
                    setIsEditModalOpen={setIsEditModalOpen}
                    setDeleteJobModal={setDeleteJobModal}
                    getDaysInStage={getDaysInStage}
                    highlight={highlight}
                  />
                ))}
                {provided.placeholder}
                {grouped[stage]?.length === 0 && (
                  <p className="text-gray-500 text-sm mt-1">No jobs in this stage.</p>
                )}
              </div>
            )}
          </Droppable>
        </div>
      ))}
    </DragDropContext>

    {/* Modals */}
    <Modal isOpen={isAddModalOpen} onClose={() => setIsAddModalOpen(false)}>
      <JobForm
        onSuccess={() => {
          setIsAddModalOpen(false);
          fetchJobs();
        }}
        onClose={() => setIsAddModalOpen(false)}
      />
    </Modal>

    <Modal
      isOpen={isEditModalOpen}
      onClose={() => {
        setIsEditModalOpen(false);
        setSelectedJob(null);
      }}
    >
      {selectedJob && (
        <JobsEdit
          job={selectedJob}
          onSuccess={() => {
            setIsEditModalOpen(false);
            setSelectedJob(null);
            fetchJobs();
          }}
          onClose={() => {
            setIsEditModalOpen(false);
            setSelectedJob(null);
          }}
        />
      )}
    </Modal>

    {deleteJobModal && (
      <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40">
        <div className="w-full max-w-md rounded-lg bg-white p-5 shadow">
          <h3 className="text-lg font-semibold mb-1">Delete Job</h3>
          <p className="text-sm text-gray-700 mb-4">
            Are you sure you want to delete "{deleteJobModal.job_title}"? This action cannot be undone.
          </p>
          <div className="flex justify-end gap-3">
            <button onClick={() => setDeleteJobModal(null)} className="px-3 py-2 rounded-md border">
              Cancel
            </button>
            <button onClick={handleDelete} className="px-3 py-2 rounded-md bg-red-600 text-white">
              Delete
            </button>
          </div>
        </div>
      </div>
    )}
  </div>
);
}
