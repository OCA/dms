// /** ********************************************************************************
//     Copyright 2024 Subteno - Timothée Vannier (https://www.subteno.com).
//     License LGPL-3.0 or later (http://www.gnu.org/licenses/lgpl).
//  **********************************************************************************/

import {useBus, useService} from "@web/core/utils/hooks";
import {useEffect, useRef, useState} from "@odoo/owl";
import {_t} from "@web/core/l10n/translation";

export async function getEntries(entry) {
    const files = [];
    if (entry.isFile) {
        const file = await new Promise((resolve, reject) => {
            entry.file(resolve, reject);
        });
        const lastIndex = entry.fullPath.lastIndexOf("/");
        const path = entry.fullPath.slice(0, lastIndex);
        files.push({file, path});
    } else if (entry.isDirectory) {
        const reader = entry.createReader();
        await new Promise((resolve, reject) => {
            reader.readEntries(async (entries) => {
                for (const e of entries) {
                    files.push(...(await getEntries(e)));
                }
                resolve();
            }, reject);
        });
    }
    return files;
}

export async function getDroppedEntries(ev) {
    const droppedItems = Array.from(ev.dataTransfer.items, (item) => ({
        entry: item.webkitGetAsEntry(),
        file: item.kind === "file" ? item.getAsFile() : null,
    }));
    const entries = await Promise.all(
        droppedItems.map(async ({entry, file}) => {
            if (entry) {
                return getEntries(entry);
            }
            return file ? [{file, path: file.name}] : [];
        })
    );
    return entries.flat();
}

export function createFileDropZoneExtension() {
    return {
        setup() {
            super.setup(...arguments);
            this.dragState = useState({
                showDragZone: false,
            });
            this.root = useRef("root");

            useEffect(
                (el) => {
                    if (!el) {
                        return;
                    }
                    const highlight = this.highlight.bind(this);
                    const unhighlight = this.unhighlight.bind(this);
                    const drop = this.onDrop.bind(this);
                    el.addEventListener("dragover", highlight);
                    el.addEventListener("dragleave", unhighlight);
                    el.addEventListener("drop", drop);
                    return () => {
                        el.removeEventListener("dragover", highlight);
                        el.removeEventListener("dragleave", unhighlight);
                        el.removeEventListener("drop", drop);
                    };
                },

                () => [document.querySelector(".o_content")]
            );
        },

        highlight(ev) {
            ev.stopPropagation();
            ev.preventDefault();
            this.dragState.showDragZone = true;
        },

        unhighlight(ev) {
            ev.stopPropagation();
            ev.preventDefault();
            this.dragState.showDragZone = false;
        },

        async onDrop(ev) {
            ev.preventDefault();
            this.dragState.showDragZone = false;
            const entries = await getDroppedEntries(ev);
            const files = entries.map(({file}) => file);
            const paths = entries.map(({path}) => path);
            await this.env.bus.trigger("change_file_input", {
                files,
                paths,
            });
        },
    };
}

export function createFileUploadExtension() {
    return {
        setup() {
            super.setup();
            this.notification = useService("notification");
            this.orm = useService("orm");
            this.http = useService("http");
            this.fileInput = useRef("fileInput");

            useBus(this.env.bus, "change_file_input", async (ev) => {
                await this.onChangeFileInput(ev);
            });
        },

        uploadDocument() {
            this.fileInput.el.click();
        },

        async onChangeFileInput(ev) {
            const self = this;
            const files = ev.detail?.files || [...this.fileInput.el.files];
            const paths = ev.detail?.paths;
            const controllerID = this.actionService.currentController.jsId;
            // Search the correct directory_id value according to the domain
            let directory_id = false;
            if (this.props.domain) {
                for (const domain_item of this.props.domain) {
                    if (domain_item.length === 3) {
                        if (
                            domain_item[0] === "directory_id" &&
                            ["=", "child_of"].includes(domain_item[1])
                        ) {
                            directory_id = domain_item[2];
                        }
                    }
                }
            }

            if (directory_id === false) {
                self.actionService.restore(controllerID);
                return self.notification.add(_t("You must select a directory first"), {
                    type: "danger",
                });
            }
            // Dropped directory can be without any files
            if (!files.length) {
                return;
            }

            const params = {
                csrf_token: odoo.csrf_token,
                ufile: files,
                directory_id: directory_id,
            };
            if (paths) {
                params.paths = paths;
            }

            const fileData = await this.http.post(
                "/web/binary/upload_dms_file",
                params,
                "text"
            );
            const result = JSON.parse(fileData);
            for (const result_item of result) {
                if (result_item.error) {
                    this.notification.add(result_item.error, {
                        type: "danger",
                        sticky: true,
                    });
                }
            }
            const searchPanelInfo = this.env.searchModel.searchPanelInfo;
            if (searchPanelInfo) {
                searchPanelInfo.loaded = false;
                searchPanelInfo.shouldReload = true;
            }
            self.actionService.restore(controllerID);
        },
    };
}
