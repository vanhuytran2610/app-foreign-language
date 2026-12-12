import { createApi } from '@reduxjs/toolkit/query/react'
import { axiosBaseQuery, type CourseProgress, type Feedback, type User, type WeakPoint, type Weekly } from '@polyglot/shared'
import type { AdminCourse, AdminCourseDetail, AdminLesson, AdminResource, AdminUserRow, Flag, Job, Overview } from './types'

export const api = createApi({
  reducerPath: 'api',
  baseQuery: axiosBaseQuery(),
  keepUnusedDataFor: 120,
  tagTypes: ['Me', 'Overview', 'Courses', 'Lesson', 'Flags', 'Resources', 'Users', 'Feedback', 'Jobs'],
  endpoints: (b) => ({
    me: b.query<User, void>({ query: () => '/auth/me', providesTags: ['Me'] }),
    login: b.mutation<User, { username: string; password: string }>({ query: (data) => ({ url: '/auth/login', method: 'POST', data }), invalidatesTags: ['Me'] }),
    logout: b.mutation<void, void>({ query: () => ({ url: '/auth/logout', method: 'POST' }) }),
    logoutAll: b.mutation<void, void>({ query: () => ({ url: '/auth/logout-all', method: 'POST' }) }),
    updateMe: b.mutation<User, { name?: string }>({ query: (data) => ({ url: '/auth/me', method: 'PATCH', data }), invalidatesTags: ['Me'] }),
    uploadAvatar: b.mutation<User, FormData>({ query: (data) => ({ url: '/auth/avatar', method: 'POST', data }), invalidatesTags: ['Me'] }),
    deleteAvatar: b.mutation<User, void>({ query: () => ({ url: '/auth/avatar', method: 'DELETE' }), invalidatesTags: ['Me'] }),
    changePassword: b.mutation<void, { current: string; new: string; confirm: string }>({ query: (data) => ({ url: '/auth/password', method: 'POST', data }) }),

    overview: b.query<Overview, void>({ query: () => '/admin/overview', providesTags: ['Overview'] }),
    courses: b.query<AdminCourse[], void>({ query: () => '/admin/courses', providesTags: ['Courses'] }),
    course: b.query<AdminCourseDetail, number>({ query: (id) => `/admin/courses/${id}`, providesTags: ['Courses'] }),
    updateCourse: b.mutation<void, { id: number; title?: string; description?: string; status?: string }>({
      query: ({ id, ...data }) => ({ url: `/admin/courses/${id}`, method: 'PATCH', data }), invalidatesTags: ['Courses'],
    }),
    updateLevel: b.mutation<void, { id: number; name?: string; goal?: string }>({
      query: ({ id, ...data }) => ({ url: `/admin/levels/${id}`, method: 'PATCH', data }), invalidatesTags: ['Courses'],
    }),
    createLesson: b.mutation<{ id: number }, { levelId: number; title: string }>({
      query: ({ levelId, title }) => ({ url: `/admin/levels/${levelId}/lessons`, method: 'POST', data: { title } }), invalidatesTags: ['Courses'],
    }),
    lesson: b.query<AdminLesson, number>({ query: (id) => `/admin/lessons/${id}`, providesTags: ['Lesson'] }),
    saveLesson: b.mutation<{ version: number; status: string }, { id: number; title: string; objectives_vi: string; est_minutes: number; content: unknown; version: number }>({
      query: ({ id, ...data }) => ({ url: `/admin/lessons/${id}`, method: 'PUT', data }), invalidatesTags: ['Lesson', 'Courses', 'Flags', 'Overview'],
    }),
    setStatus: b.mutation<{ status: string }, { id: number; status: string }>({
      query: ({ id, status }) => ({ url: `/admin/lessons/${id}/status`, method: 'POST', data: { status } }), invalidatesTags: ['Lesson', 'Courses', 'Flags', 'Overview'],
    }),
    deleteLesson: b.mutation<void, number>({ query: (id) => ({ url: `/admin/lessons/${id}`, method: 'DELETE' }), invalidatesTags: ['Courses'] }),
    validate: b.mutation<{ flags: { rule: string; severity: string; message: string; step_id: string | null }[] }, { content: unknown; lang: string; level: number }>({
      query: (data) => ({ url: '/admin/validate', method: 'POST', data }),
    }),

    flags: b.query<Flag[], { status?: string; source?: string }>({ query: (params) => ({ url: '/admin/flags', params }), providesTags: ['Flags'] }),
    updateFlag: b.mutation<Flag, { id: number; status: string }>({
      query: ({ id, status }) => ({ url: `/admin/flags/${id}`, method: 'PATCH', data: { status } }), invalidatesTags: ['Flags', 'Lesson', 'Overview', 'Courses'],
    }),

    resources: b.query<AdminResource[], { status?: string }>({ query: (params) => ({ url: '/admin/resources', params }), providesTags: ['Resources'] }),
    addResource: b.mutation<AdminResource, { lessonId: number; kind: string; url: string; title?: string; summary_vi?: string; excerpt?: string; start_s?: number; end_s?: number }>({
      query: ({ lessonId, ...data }) => ({ url: `/admin/lessons/${lessonId}/resources`, method: 'POST', data }), invalidatesTags: ['Resources', 'Lesson', 'Flags'],
    }),
    updateResource: b.mutation<AdminResource, { id: number; status?: string }>({
      query: ({ id, ...data }) => ({ url: `/admin/resources/${id}`, method: 'PATCH', data }), invalidatesTags: ['Resources', 'Lesson'],
    }),
    deleteResource: b.mutation<void, number>({ query: (id) => ({ url: `/admin/resources/${id}`, method: 'DELETE' }), invalidatesTags: ['Resources', 'Lesson'] }),
    resourceQuestions: b.mutation<{ status: string }, number>({ query: (id) => ({ url: `/admin/resources/${id}/questions`, method: 'POST' }), invalidatesTags: ['Lesson', 'Courses'] }),

    users: b.query<{ total: number; items: AdminUserRow[] }, { q?: string; page?: number }>({ query: (params) => ({ url: '/admin/users', params }), providesTags: ['Users'] }),
    user: b.query<{ user: AdminUserRow & { daily_goal_min: number }; weekly: Weekly; courses: CourseProgress[]; weak_points: WeakPoint[] }, number>({ query: (id) => `/admin/users/${id}`, providesTags: ['Users'] }),
    setRole: b.mutation<void, { id: number; role: string }>({ query: ({ id, role }) => ({ url: `/admin/users/${id}/role`, method: 'PATCH', data: { role } }), invalidatesTags: ['Users'] }),

    feedback: b.query<{ counts: Record<string, number>; unread: number; items: Feedback[] }, { status?: string; type?: string }>({ query: (params) => ({ url: '/admin/feedback', params }), providesTags: ['Feedback'] }),
    readFeedback: b.mutation<void, number>({ query: (id) => ({ url: `/admin/feedback/${id}/read`, method: 'POST' }), invalidatesTags: ['Feedback', 'Overview'] }),
    readAllFeedback: b.mutation<{ marked: number }, void>({ query: () => ({ url: '/admin/feedback/read-all', method: 'POST' }), invalidatesTags: ['Feedback', 'Overview'] }),
    updateFeedback: b.mutation<Feedback, { id: number; status: string; reply: string }>({
      query: ({ id, ...data }) => ({ url: `/admin/feedback/${id}`, method: 'PATCH', data }), invalidatesTags: ['Feedback', 'Overview'],
    }),

    generate: b.mutation<Job, { level_id: number; count: number; hint: string }>({ query: (data) => ({ url: '/admin/ai/generate', method: 'POST', data }), invalidatesTags: ['Jobs'] }),
    jobs: b.query<Job[], void>({ query: () => '/admin/ai/jobs', providesTags: ['Jobs'] }),
    job: b.query<Job, number>({ query: (id) => `/admin/ai/jobs/${id}` }),
  }),
})

export const {
  useMeQuery, useLoginMutation, useLogoutMutation, useLogoutAllMutation, useUpdateMeMutation, useUploadAvatarMutation, useDeleteAvatarMutation, useChangePasswordMutation, useOverviewQuery, useCoursesQuery, useCourseQuery, useUpdateCourseMutation, useUpdateLevelMutation,
  useCreateLessonMutation, useLessonQuery, useSaveLessonMutation, useSetStatusMutation, useDeleteLessonMutation, useValidateMutation,
  useFlagsQuery, useUpdateFlagMutation, useResourcesQuery, useAddResourceMutation, useUpdateResourceMutation, useDeleteResourceMutation,
  useResourceQuestionsMutation, useUsersQuery, useUserQuery, useSetRoleMutation, useFeedbackQuery, useReadFeedbackMutation, useReadAllFeedbackMutation, useUpdateFeedbackMutation,
  useGenerateMutation, useJobsQuery, useJobQuery,
} = api
