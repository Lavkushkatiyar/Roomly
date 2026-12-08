import { useState } from "react";

import "./GuestActivity.css";

const SERVICE_CATEGORIES = [
  {
    name: "Housekeeping",
    services:
      "Room cleaning, fresh towels, pillow menu, toiletries, laundry, extra bedding, turndown service",
  },
  {
    name: "Dining & Beverages",
    services:
      "Breakfast, lunch, dinner, snacks, beverages, bottled water, dietary meals, restaurant reservations",
  },
  {
    name: "Room Assistance",
    services:
      "AC, plumbing, electrical, TV, Wi-Fi, door lock, safe and general maintenance",
  },
];

function formatRequestLabel(value) {
  return value
    .toLowerCase()
    .split("_")
    .map((word) => word.charAt(0).toUpperCase() + word.slice(1))
    .join(" ");
}

function formatRequestTime(value) {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) {
    return "Submission time unavailable";
  }

  return `Submitted ${date.toLocaleString(undefined, {
    dateStyle: "medium",
    timeStyle: "short",
  })}`;
}

function ServiceCategory({ name, services }) {
  const [expanded, setExpanded] = useState(false);

  return (
    <article className="guest-call__service-card">
      <h3 className="guest-call__service-name">{name}</h3>
      <p
        className={`guest-call__service-list${expanded ? " guest-call__service-list--expanded" : ""}`}
      >
        {services}
      </p>
      <button
        className="guest-call__service-toggle"
        type="button"
        aria-expanded={expanded}
        onClick={() => setExpanded((current) => !current)}
      >
        {expanded ? "Show less" : "Show more"}
      </button>
    </article>
  );
}

function ServiceCategoryIcon() {
  return (
    <span className="guest-call__activity-icon" aria-hidden="true">
      <svg viewBox="0 0 24 24" fill="none">
        <path
          d="M4 10.5 12 4l8 6.5V20H4v-9.5Z"
          stroke="currentColor"
          strokeWidth="1.5"
          strokeLinejoin="round"
        />
        <path
          d="M9 20v-6h6v6M8 10h.01M12 10h.01M16 10h.01"
          stroke="currentColor"
          strokeWidth="1.5"
          strokeLinecap="round"
        />
      </svg>
    </span>
  );
}

function RequestListIcon() {
  return (
    <span className="guest-call__activity-icon" aria-hidden="true">
      <svg viewBox="0 0 24 24" fill="none">
        <path
          d="M6 4.5h12v15H6zM9 8h6M9 11.5h6M9 15h3"
          stroke="currentColor"
          strokeWidth="1.5"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
      </svg>
    </span>
  );
}

function RequestsContent({ requests, status, error, onRetry }) {
  if (status === "loading") {
    return (
      <div className="guest-call__activity-card" role="status">
        <p>Loading your requests…</p>
      </div>
    );
  }

  if (status === "error") {
    return (
      <div className="guest-call__activity-card">
        <p role="alert">{error}</p>
        <button
          className="guest-call__requests-retry"
          type="button"
          onClick={onRetry}
        >
          Try again
        </button>
      </div>
    );
  }

  if (requests.length === 0) {
    return (
      <div className="guest-call__activity-card">
        <p>No confirmed requests for this room yet.</p>
      </div>
    );
  }

  return (
    <div className="guest-call__request-list">
      {requests.map((request) => (
        <article
          className="guest-call__activity-card guest-call__request-card"
          key={request.id}
        >
          <div className="guest-call__request-meta">
            <span className="guest-call__request-category">
              {formatRequestLabel(request.category)}
            </span>
            <span
              className={`guest-call__request-status guest-call__request-status--${request.status.toLowerCase()}`}
            >
              {formatRequestLabel(request.status)}
            </span>
          </div>
          <p className="guest-call__request-summary">{request.staff_summary}</p>
          <time
            className="guest-call__request-time"
            dateTime={request.created_at}
          >
            {formatRequestTime(request.created_at)}
          </time>
        </article>
      ))}
    </div>
  );
}

export function GuestActivity({
  requests,
  requestsStatus,
  requestsError,
  onRetryRequests,
}) {
  return (
    <div className="guest-call__activity">
      <section
        className="guest-call__activity-section"
        aria-labelledby="guest-services-title"
      >
        <div className="guest-call__activity-heading">
          <ServiceCategoryIcon />
          <h2 className="guest-call__activity-title" id="guest-services-title">
            Your Services
          </h2>
        </div>
        <div className="guest-call__service-listing">
          {SERVICE_CATEGORIES.map((category) => (
            <ServiceCategory
              key={category.name}
              name={category.name}
              services={category.services}
            />
          ))}
        </div>
      </section>

      <section
        className="guest-call__activity-section"
        id="guest-requests"
        aria-labelledby="guest-requests-title"
      >
        <div className="guest-call__activity-heading">
          <RequestListIcon />
          <h2 className="guest-call__activity-title" id="guest-requests-title">
            Your Requests
          </h2>
        </div>
        <RequestsContent
          requests={requests}
          status={requestsStatus}
          error={requestsError}
          onRetry={onRetryRequests}
        />
      </section>
    </div>
  );
}
