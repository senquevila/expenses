import apiClient from "@/_libs/api/client";
import {
  type Step1Upload,
  Step1UploadSchema,
  type Upload,
  type UploadGaps,
  UploadGapsSchema,
  UploadSchema,
  type UploadTemplate,
  type UploadTemplateRequest,
  UploadTemplateSchema,
} from "@/_models/upload.model";

export interface UploadPage {
  count: number;
  next: string | null;
  previous: string | null;
  results: Upload[];
}

export const uploadService = {
  async getPage(
    page = 1,
    filters: { identifier?: string; upload_type?: string } = {},
  ): Promise<UploadPage> {
    const response = await apiClient.get("uploads/", {
      params: { page, ordering: "-created", ...filters },
    });
    const raw = response.data;
    return {
      count: raw.count ?? 0,
      next: raw.next ?? null,
      previous: raw.previous ?? null,
      results: raw.results ?? [],
    };
  },

  async getById(id: number): Promise<Upload> {
    const response = await apiClient.get(`uploads/${id}/`);
    return UploadSchema.parse(response.data);
  },

  async getGaps(includeCurrentMonth = false): Promise<UploadGaps> {
    const response = await apiClient.get("uploads/gaps/", {
      params: { include_current_month: includeCurrentMonth },
    });
    return UploadGapsSchema.parse(response.data);
  },

  async getIdentifiers(): Promise<string[]> {
    const response = await apiClient.get("uploads/identifiers/");
    return response.data.identifiers ?? [];
  },

  async getTemplates(activeOnly = false): Promise<UploadTemplate[]> {
    const response = await apiClient.get("upload_templates/", {
      params: activeOnly ? { active: true } : {},
    });
    return UploadTemplateSchema.array().parse(response.data);
  },

  async saveTemplate(
    data: UploadTemplateRequest,
    id?: number,
  ): Promise<UploadTemplate> {
    const response = id
      ? await apiClient.put(`upload_templates/${id}/`, data)
      : await apiClient.post("upload_templates/", data);
    return UploadTemplateSchema.parse(response.data);
  },

  async deleteTemplate(id: number): Promise<void> {
    await apiClient.delete(`upload_templates/${id}/`);
  },

  async step1(file: File, identifier?: string): Promise<Step1Upload> {
    const formData = new FormData();
    formData.append("file", file);
    if (identifier) formData.append("identifier", identifier);
    const response = await apiClient.post("uploads/step1/", formData, {
      headers: { "Content-Type": "multipart/form-data" },
    });
    return Step1UploadSchema.parse(response.data);
  },

  async step2(
    id: number,
    result: unknown,
    templateId: number | null = null,
  ): Promise<Upload> {
    const response = await apiClient.post(`uploads/${id}/step2/`, {
      result,
      template: templateId,
      start_date: null,
      end_date: null,
    });
    return UploadSchema.parse(response.data);
  },

  /** Original CSV from the server, to resume a PENDING/FAILED upload. */
  async getFile(upload: Upload): Promise<File> {
    const response = await apiClient.get(`uploads/${upload.id}/file/`, {
      responseType: "blob",
    });
    const name = upload.file?.split("/").pop() ?? `upload-${upload.id}.csv`;
    return new File([response.data], name);
  },

  async delete(id: number): Promise<void> {
    await apiClient.delete(`uploads/${id}/`);
  },

  async getAll(): Promise<Upload[]> {
    const all: Upload[] = [];
    let page = 1;
    for (;;) {
      const res = await this.getPage(page);
      all.push(...res.results);
      if (!res.next) break;
      page++;
    }
    return all;
  },
};
