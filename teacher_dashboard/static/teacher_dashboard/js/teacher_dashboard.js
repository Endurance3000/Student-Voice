/**
 * Student's Voice — Staff Dashboard
 * Small, targeted JS enhancements only — no animation libraries, per spec.
 */
document.addEventListener("DOMContentLoaded", function () {
  function renderNotifications(root, data) {
    if (!root || !data) {
      return;
    }

    var badge = document.getElementById("svNotificationBadge");
    var countLabel = document.getElementById("svNotificationCountLabel");
    var list = document.getElementById("svNotificationList");

    if (badge) {
      badge.textContent = data.unread_count || 0;
      badge.classList.toggle("d-none", !data.unread_count);
    }

    if (countLabel) {
      countLabel.textContent = (data.unread_count || 0) + " unread";
    }

    if (!list) {
      return;
    }

    list.innerHTML = "";

    if (!data.notifications || data.notifications.length === 0) {
      var empty = document.createElement("div");
      empty.className = "dropdown-item-text text-center text-muted small py-4 sv-notification-empty";
      empty.textContent = "No notifications yet.";
      list.appendChild(empty);
      return;
    }

    var fragment = document.createDocumentFragment();

    data.notifications.forEach(function (notification) {
      var link = document.createElement("a");
      link.href = notification.open_url;
      link.className = "list-group-item list-group-item-action sv-notification-item " +
        (notification.is_read ? "is-read" : "is-unread");

      var topRow = document.createElement("div");
      topRow.className = "d-flex align-items-start justify-content-between gap-2";

      var body = document.createElement("div");
      body.className = "flex-grow-1";

      var title = document.createElement("div");
      title.className = "sv-notification-title text-truncate";
      title.textContent = notification.complaint_title;

      var desc = document.createElement("div");
      desc.className = "sv-notification-desc";
      desc.textContent = notification.short_description;

      var state = document.createElement("span");
      state.className = "badge " + (notification.is_read ? "text-bg-light border" : "text-bg-primary");
      state.textContent = notification.is_read ? "Read" : "Unread";

      body.appendChild(title);
      body.appendChild(desc);
      topRow.appendChild(body);
      topRow.appendChild(state);

      var meta = document.createElement("div");
      meta.className = "d-flex align-items-center justify-content-between gap-2 mt-2 sv-notification-meta";

      var received = document.createElement("span");
      received.textContent = notification.received_at_display;

      var department = document.createElement("span");
      department.textContent = notification.complaint_department || notification.complaint_id;

      meta.appendChild(received);
      meta.appendChild(department);

      link.appendChild(topRow);
      link.appendChild(meta);
      fragment.appendChild(link);
    });

    list.appendChild(fragment);
  }

  function refreshNotifications() {
    var toggle = document.getElementById("svNotificationToggle");
    if (!toggle) {
      return;
    }

    var feedUrl = toggle.getAttribute("data-sv-notification-feed-url");
    if (!feedUrl) {
      return;
    }

    fetch(feedUrl, {
      headers: {
        "X-Requested-With": "XMLHttpRequest"
      }
    })
      .then(function (response) {
        if (!response.ok) {
          throw new Error("Failed to load notifications");
        }
        return response.json();
      })
      .then(function (data) {
        renderNotifications(toggle, data);
      })
      .catch(function () {
        // Keep the current UI if polling fails; the next interval will retry.
      });
  }

  // ---------------------------------------------------------------------
  // Section 7: Dashboard filters — auto-submit when status/sort change so
  // staff don't have to hunt for a separate "Apply" button. The search
  // box still submits on Enter / button click (see dashboard.html).
  // ---------------------------------------------------------------------
  document.querySelectorAll("[data-sv-autosubmit]").forEach(function (el) {
    el.addEventListener("change", function () {
      el.closest("form").submit();
    });
  });

  refreshNotifications();
  window.setInterval(refreshNotifications, 15000);

  // ---------------------------------------------------------------------
  // Section 5: Forward Complaint — confirm before moving a complaint out
  // of the current staff member's queue, since the action is not reversible
  // from this dashboard.
  // ---------------------------------------------------------------------
  var forwardForm = document.getElementById("sv-forward-form");
  if (forwardForm) {
    forwardForm.addEventListener("submit", function (event) {
      var select = document.getElementById("id_department");
      var deptLabel = select ? select.options[select.selectedIndex].text : "the selected department";
      var confirmed = window.confirm(
        "Forward this complaint to " + deptLabel + "? " +
        "It will move out of your dashboard once forwarded."
      );
      if (!confirmed) {
        event.preventDefault();
      }
    });
  }

  // ---------------------------------------------------------------------
  // Enable Bootstrap tooltips (e.g. truncated titles in the table).
  // ---------------------------------------------------------------------
  document.querySelectorAll('[data-bs-toggle="tooltip"]').forEach(function (el) {
    new bootstrap.Tooltip(el);
  });

  // ---------------------------------------------------------------------
  // Attached complaint image: click to view full size in a lightbox modal
  // instead of navigating away.
  // ---------------------------------------------------------------------
  var modalImg = document.getElementById("sv-image-modal-img");
  document.querySelectorAll(".sv-complaint-thumb").forEach(function (thumb) {
    thumb.addEventListener("click", function () {
      if (modalImg) {
        modalImg.setAttribute("src", thumb.getAttribute("data-src") || thumb.getAttribute("src"));
      }
    });
  });
});
