// Copyright (c) 2026, Agilasoft Technologies Inc. and contributors
// Vehicle Unit Details: photo gallery from attachments, identity header, and field card.

(function () {
	"use strict";

	const IMAGE_EXT = /\.(png|jpe?g|gif|webp|bmp|svg)(\?|#|$)/i;
	const CSS_ID = "autods-vu-form-css";
	const LIGHTBOX_ID = "autods-vu-lightbox";

	function esc(value) {
		return frappe.utils.escape_html(value == null || value === "" ? "" : String(value));
	}

	function attr_url(url) {
		if (!url) return "";
		return String(url).replace(/"/g, "%22").replace(/</g, "%3C").replace(/`/g, "%60");
	}

	function file_to_img_src(file_url) {
		if (!file_url) return "";
		let url = String(file_url).trim();
		if (frappe.utils.is_url(url)) {
			return encodeURI(url).replace(/#/g, "%23");
		}
		url = frappe.utils.get_file_link(url);
		if (!frappe.utils.is_url(url)) {
			if (url.indexOf("/") !== 0) {
				url = "/" + url;
			}
			if (frappe.urllib && frappe.urllib.get_full_url) {
				url = frappe.urllib.get_full_url(url);
			}
		}
		return encodeURI(url).replace(/#/g, "%23");
	}

	function ensure_css() {
		if (
			document.getElementById(CSS_ID) ||
			document.querySelector('link[href*="vehicle_unit_form.css"]')
		) {
			return;
		}
		const link = document.createElement("link");
		link.id = CSS_ID;
		link.rel = "stylesheet";
		link.href = "/assets/autods/css/vehicle_unit_form.css";
		document.head.appendChild(link);
	}

	function is_image_attachment(file) {
		if (!file) return false;
		const name = file.file_name || file.file_url || "";
		if (file.is_folder) return false;
		if (file.file_type && String(file.file_type).toLowerCase().indexOf("image") === 0) {
			return true;
		}
		return IMAGE_EXT.test(name) || IMAGE_EXT.test(file.file_url || "");
	}

	function photo_key(file_url) {
		return String(file_url || "")
			.trim()
			.split("?")[0]
			.toLowerCase();
	}

	function collect_photos(frm) {
		const photos = [];
		const seen = {};

		function add(file_url, file_name) {
			const key = photo_key(file_url);
			if (!key || seen[key]) return;
			seen[key] = true;
			photos.push({
				file_url: file_url,
				file_name: file_name || file_url,
				src: file_to_img_src(file_url),
			});
		}

		const attachments = (frm.get_docinfo && frm.get_docinfo().attachments) || [];
		attachments.forEach((file) => {
			if (is_image_attachment(file) && file.file_url) {
				add(file.file_url, file.file_name);
			}
		});

		// The hidden Image field is a fallback only when the unit has no photo attachments.
		if (!photos.length && frm.doc.image) {
			add(frm.doc.image, frm.doc.image);
		}

		return photos;
	}

	function details_tab(frm) {
		const tabs = (frm.layout && frm.layout.tabs) || [];
		return (
			tabs.find((tab) => tab.df && tab.df.fieldname === "__details") ||
			tabs.find((tab) => tab.label === __("Details") || tab.label === "Details") ||
			tabs[0] ||
			null
		);
	}

	function can_add_photo(frm) {
		if (frm.is_new() || frm.read_only) return false;
		if (typeof frm.has_perm === "function") return !!frm.has_perm("write");
		return !!(frappe.model && frappe.model.can_write && frappe.model.can_write(frm.doctype));
	}

	function status_class(status) {
		const value = String(status || "").toLowerCase();
		if (value === "available") return "is-available";
		if (value === "reserved") return "is-reserved";
		if (value === "sold") return "is-sold";
		if (value === "in service") return "is-service";
		return "is-neutral";
	}

	function summary_line(frm) {
		const doc = frm.doc;
		const titles = frm._autods_vu_titles || {};
		const parts = [];
		const identity = [doc.make, titles.variant || titles.model || doc.variant || doc.model]
			.filter(Boolean)
			.join(" ");
		if (identity) parts.push(identity);
		if (doc.year_model) parts.push(String(doc.year_model));
		if (doc.color) parts.push(doc.color);
		return parts.join(" · ");
	}

	function load_summary_titles(frm) {
		const jobs = [];
		const titles = {};
		function read(doctype, name, field, key) {
			if (!name) return;
			jobs.push(
				new Promise((resolve) => {
					frappe.db.get_value(doctype, name, field, (row) => {
						titles[key] = (row && row[field]) || name;
						resolve();
					});
				})
			);
		}
		read("Vehicle Make", frm.doc.make, "description", "make");
		read("Vehicle Model", frm.doc.model, "description", "model");
		read("Vehicle Variant", frm.doc.variant, "variant_name", "variant");
		return Promise.all(jobs).then(() => {
			frm._autods_vu_titles = titles;
		});
	}

	function placeholder_markup() {
		return `
			<div class="autods-vu-placeholder" aria-hidden="true">
				<svg viewBox="0 0 240 140" role="img" focusable="false">
					<rect x="18" y="62" width="204" height="42" rx="16"></rect>
					<path d="M48 62 L72 34 H168 L196 62"></path>
					<circle cx="70" cy="108" r="16"></circle>
					<circle cx="170" cy="108" r="16"></circle>
					<circle cx="70" cy="108" r="6"></circle>
					<circle cx="170" cy="108" r="6"></circle>
					<rect x="86" y="40" width="32" height="18" rx="3"></rect>
					<rect x="124" y="40" width="32" height="18" rx="3"></rect>
				</svg>
				<span>${esc(__("No photos yet"))}</span>
			</div>
		`;
	}

	function ensure_shell(frm) {
		const tab = details_tab(frm);
		if (!tab || !tab.wrapper || !tab.wrapper.length) return null;

		let $shell = tab.wrapper.children(".autods-vu-shell");
		if (!$shell.length) {
			$shell = $(`
				<div class="autods-vu-shell">
					<div class="autods-vu-gallery" data-autods-vu-gallery></div>
					<div class="autods-vu-main">
						<div class="autods-vu-hero" data-autods-vu-hero></div>
						<div class="autods-vu-card">
							<div class="autods-vu-card-head">
								<span class="autods-vu-card-icon" aria-hidden="true">
									<svg viewBox="0 0 24 24" width="18" height="18">
										<path d="M4 13 L6.5 8 H17.5 L20 13 V18 H18.2 A2.2 2.2 0 0 1 14 18 H10 A2.2 2.2 0 0 1 5.8 18 H4 Z"></path>
										<circle cx="8" cy="18" r="1.4"></circle>
										<circle cx="16" cy="18" r="1.4"></circle>
									</svg>
								</span>
								<span>${esc(__("Vehicle Information"))}</span>
							</div>
							<div class="autods-vu-card-body" data-autods-vu-fields></div>
						</div>
					</div>
				</div>
			`);
			tab.wrapper.prepend($shell);
		}

		const $body = $shell.find("[data-autods-vu-fields]");
		tab.wrapper.children(".form-section").appendTo($body);
		return $shell;
	}

	function render_hero(frm, $shell) {
		const $hero = $shell.find("[data-autods-vu-hero]");
		const plate = (frm.doc.plate_no || "").trim();
		const heading = plate || (frm.is_new() ? __("New Vehicle Unit") : frm.doc.name);
		const status = frm.doc.status || "";
		const summary = summary_line(frm);
		$hero.html(`
			<div class="autods-vu-hero-title">
				<span class="autods-vu-plate">${esc(heading)}</span>
				${status ? `<span class="autods-vu-status ${status_class(status)}">${esc(__(status))}</span>` : ""}
			</div>
			${summary ? `<div class="autods-vu-summary">${esc(summary)}</div>` : ""}
		`);
	}

	function current_index(frm, photos) {
		const max = Math.max(photos.length - 1, 0);
		let index = cint(frm._autods_vu_photo_index || 0);
		if (index > max) index = max;
		if (index < 0) index = 0;
		frm._autods_vu_photo_index = index;
		return index;
	}

	function render_gallery(frm, $shell) {
		const photos = collect_photos(frm);
		frm._autods_vu_photos = photos;
		const index = current_index(frm, photos);
		const $gallery = $shell.find("[data-autods-vu-gallery]");
		const add_btn = can_add_photo(frm)
			? `<button type="button" class="autods-vu-thumb autods-vu-add" data-autods-vu-add>
					<span class="autods-vu-add-plus">+</span>
					<span>${esc(__("Add Photo"))}</span>
				</button>`
			: frm.is_new()
			? `<button type="button" class="autods-vu-thumb autods-vu-add" data-autods-vu-add
						title="${esc(__("Save the Vehicle Unit before adding photos."))}">
						<span class="autods-vu-add-plus">+</span>
						<span>${esc(__("Add Photo"))}</span>
					</button>`
			: "";

		if (!photos.length) {
			$gallery.html(`
				<div class="autods-vu-stage is-empty">
					${placeholder_markup()}
				</div>
				<div class="autods-vu-thumbs">${add_btn}</div>
			`);
			return;
		}

		const photo = photos[index];
		const thumbs = photos
			.map((item, i) => {
				return `<button type="button" class="autods-vu-thumb${
					i === index ? " is-active" : ""
				}" data-autods-vu-index="${i}" title="${esc(item.file_name)}">
					<img src="${attr_url(item.src)}" alt="${esc(item.file_name)}" />
				</button>`;
			})
			.join("");

		$gallery.html(`
			<div class="autods-vu-stage">
				<button type="button" class="autods-vu-nav autods-vu-prev" data-autods-vu-prev
					aria-label="${esc(__("Previous photo"))}" ${photos.length < 2 ? "disabled" : ""}>‹</button>
				<button type="button" class="autods-vu-open" data-autods-vu-open
					aria-label="${esc(__("Open photo larger"))}">
					<img src="${attr_url(photo.src)}" alt="${esc(photo.file_name)}" />
				</button>
				<button type="button" class="autods-vu-nav autods-vu-next" data-autods-vu-next
					aria-label="${esc(__("Next photo"))}" ${photos.length < 2 ? "disabled" : ""}>›</button>
				<button type="button" class="autods-vu-expand" data-autods-vu-open
					aria-label="${esc(__("Open photo larger"))}">
					<svg viewBox="0 0 24 24" width="16" height="16" aria-hidden="true">
						<path d="M9 4 H4 V9 M15 4 H20 V9 M9 20 H4 V15 M15 20 H20 V15"></path>
					</svg>
				</button>
				<div class="autods-vu-count">${index + 1} / ${photos.length}</div>
			</div>
			<div class="autods-vu-thumbs">${thumbs}${add_btn}</div>
		`);
	}

	function close_lightbox() {
		$(document).off("keydown.autodsVuLightbox");
		$("#" + LIGHTBOX_ID).remove();
	}

	function open_lightbox(frm) {
		const photos = frm._autods_vu_photos || [];
		if (!photos.length) return;
		const index = current_index(frm, photos);
		const photo = photos[index];
		close_lightbox();

		const $box = $(`
			<div id="${LIGHTBOX_ID}" class="autods-vu-lightbox" role="dialog" aria-modal="true"
				aria-label="${esc(__("Vehicle photo"))}">
				<button type="button" class="autods-vu-lightbox-close" data-autods-vu-close
					aria-label="${esc(__("Close"))}">×</button>
				<button type="button" class="autods-vu-nav autods-vu-prev" data-autods-vu-prev
					aria-label="${esc(__("Previous photo"))}" ${photos.length < 2 ? "disabled" : ""}>‹</button>
				<img src="${attr_url(photo.src)}" alt="${esc(photo.file_name)}" />
				<button type="button" class="autods-vu-nav autods-vu-next" data-autods-vu-next
					aria-label="${esc(__("Next photo"))}" ${photos.length < 2 ? "disabled" : ""}>›</button>
				<div class="autods-vu-count">${index + 1} / ${photos.length}</div>
			</div>
		`);
		$("body").append($box);

		$box.on("click", function (event) {
			if (event.target === this) close_lightbox();
		});
		$box.on("click", "[data-autods-vu-close]", close_lightbox);
		$box.on("click", "[data-autods-vu-prev]", function (event) {
			event.preventDefault();
			step_photo(frm, -1, true);
		});
		$box.on("click", "[data-autods-vu-next]", function (event) {
			event.preventDefault();
			step_photo(frm, 1, true);
		});

		$(document).on("keydown.autodsVuLightbox", function (event) {
			if (event.key === "Escape") {
				close_lightbox();
			} else if (event.key === "ArrowLeft") {
				step_photo(frm, -1, true);
			} else if (event.key === "ArrowRight") {
				step_photo(frm, 1, true);
			}
		});
	}

	function refresh_gallery_only(frm) {
		const $shell = ensure_shell(frm);
		if ($shell) render_gallery(frm, $shell);
	}

	function sync_image_field(frm) {
		if (frm.is_new() || !frm.doc.image) return;
		const attachments = (frm.get_docinfo && frm.get_docinfo().attachments) || [];
		const image_key = photo_key(frm.doc.image);
		const still_attached = attachments.some((file) => photo_key(file.file_url) === image_key);
		if (still_attached) return;

		const photos = collect_photos(frm);
		const next_image = photos.length ? photos[0].file_url : "";
		const was_dirty = frm.is_dirty();
		frm.set_value("image", next_image);
		if (!was_dirty) {
			frm.save();
		}
	}

	function step_photo(frm, delta, keep_lightbox) {
		const photos = frm._autods_vu_photos || collect_photos(frm);
		if (photos.length < 2) return;
		const next = (current_index(frm, photos) + delta + photos.length) % photos.length;
		frm._autods_vu_photo_index = next;
		refresh_gallery_only(frm);
		if (keep_lightbox && $("#" + LIGHTBOX_ID).length) {
			open_lightbox(frm);
		}
	}

	function add_photo(frm) {
		if (frm.is_new()) {
			frappe.msgprint(__("Save the Vehicle Unit before adding photos."));
			return;
		}
		if (!can_add_photo(frm)) {
			frappe.msgprint(__("You do not have permission to add photos."));
			return;
		}

		new frappe.ui.FileUploader({
			doctype: frm.doctype,
			docname: frm.docname,
			folder: "Home/Attachments",
			restrictions: {
				allowed_file_types: ["image/*"],
			},
			on_success(file) {
				const apply = function () {
					if (file && file.file_url && !frm.doc.image) {
						frm.set_value("image", file.file_url);
						frm.save().then(() => frm.reload_doc());
						return;
					}
					frm.reload_doc();
				};
				if (frm.is_dirty()) {
					frm.save().then(apply);
				} else {
					apply();
				}
			},
		});
	}

	function bind_gallery(frm, $shell) {
		$shell.off(".autodsVu");
		$shell.on("click.autodsVu", "[data-autods-vu-prev]", function (event) {
			event.preventDefault();
			step_photo(frm, -1, false);
		});
		$shell.on("click.autodsVu", "[data-autods-vu-next]", function (event) {
			event.preventDefault();
			step_photo(frm, 1, false);
		});
		$shell.on("click.autodsVu", "[data-autods-vu-index]", function (event) {
			event.preventDefault();
			frm._autods_vu_photo_index = cint($(this).attr("data-autods-vu-index"));
			refresh_gallery_only(frm);
		});
		$shell.on("click.autodsVu", "[data-autods-vu-open]", function (event) {
			event.preventDefault();
			open_lightbox(frm);
		});
		$shell.on("click.autodsVu", "[data-autods-vu-add]", function (event) {
			event.preventDefault();
			add_photo(frm);
		});
	}

	function decorate_footer(frm) {
		const $footer = $(frm.wrapper).find(".form-footer");
		if (!$footer.length) return;
		$footer.addClass("autods-vu-footer");
	}

	function render(frm) {
		if (!frm || frm.doctype !== "Vehicle Unit") return;
		ensure_css();
		$(frm.wrapper).addClass("autods-vu-form");
		if (frm.page && frm.page.wrapper) {
			$(frm.page.wrapper).addClass("autods-vu-form");
		}

		const $shell = ensure_shell(frm);
		if (!$shell) return;
		render_hero(frm, $shell);
		render_gallery(frm, $shell);
		bind_gallery(frm, $shell);
		decorate_footer(frm);
		load_summary_titles(frm).then(() => {
			const $current = ensure_shell(frm);
			if ($current) render_hero(frm, $current);
		});
		$(frm.wrapper)
			.off("render_complete.autodsVu")
			.on("render_complete.autodsVu", function () {
				decorate_footer(frm);
			});
		$(frm.wrapper)
			.off("attachments_change.autodsVu")
			.on("attachments_change.autodsVu", function () {
				sync_image_field(frm);
				refresh_gallery_only(frm);
			});
	}

	frappe.ui.form.on("Vehicle Unit", {
		onload_post_render(frm) {
			render(frm);
		},
		refresh(frm) {
			render(frm);
		},
		plate_no(frm) {
			render(frm);
		},
		status(frm) {
			render(frm);
		},
		make(frm) {
			render(frm);
		},
		model(frm) {
			render(frm);
		},
		variant(frm) {
			render(frm);
		},
		year_model(frm) {
			render(frm);
		},
		color(frm) {
			render(frm);
		},
		image(frm) {
			render(frm);
		},
	});
})();
