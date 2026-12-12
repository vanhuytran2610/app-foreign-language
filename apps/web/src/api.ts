import { createApi } from '@reduxjs/toolkit/query/react'
import {
  axiosBaseQuery, type CourseDetail, type CourseSummary, type Feedback, type LessonFull, type Progress, type SpeechResult, type User,
} from '@polyglot/shared'

export const api = createApi({
  reducerPath: 'api',
  baseQuery: axiosBaseQuery(),
  keepUnusedDataFor: 300, // giữ cache 5 phút: quay lại trang trong thời gian này không gọi lại API
  // Số liệu chỉ gọi lại khi có thay đổi thật (tag bị invalidate sau khi làm bài / hoàn thành bài), không refetch khi mount hay khi đổi tab
  tagTypes: ['Me', 'Courses', 'Progress', 'Feedback'],
  endpoints: (b) => ({
    me: b.query<User, void>({ query: () => '/auth/me', providesTags: ['Me'] }),
    login: b.mutation<User, { username: string; password: string }>({
      query: (data) => ({ url: '/auth/login', method: 'POST', data }), invalidatesTags: ['Me', 'Courses', 'Progress', 'Feedback'],
    }),
    register: b.mutation<User, { username: string; name: string; password: string; confirm_password: string }>({
      query: (data) => ({ url: '/auth/register', method: 'POST', data }), invalidatesTags: ['Me', 'Courses', 'Progress', 'Feedback'],
    }),
    logout: b.mutation<void, void>({ query: () => ({ url: '/auth/logout', method: 'POST' }) }),
    logoutAll: b.mutation<void, void>({ query: () => ({ url: '/auth/logout-all', method: 'POST' }) }),
    updateMe: b.mutation<User, { name?: string; daily_goal_min?: number }>({ query: (data) => ({ url: '/auth/me', method: 'PATCH', data }), invalidatesTags: ['Me'] }),
    uploadAvatar: b.mutation<User, FormData>({ query: (data) => ({ url: '/auth/avatar', method: 'POST', data }), invalidatesTags: ['Me'] }),
    deleteAvatar: b.mutation<User, void>({ query: () => ({ url: '/auth/avatar', method: 'DELETE' }), invalidatesTags: ['Me'] }),
    changePassword: b.mutation<void, { current: string; new: string; confirm: string }>({ query: (data) => ({ url: '/auth/password', method: 'POST', data }) }),

    courses: b.query<CourseSummary[], void>({ query: () => '/courses', providesTags: ['Courses'] }),
    course: b.query<CourseDetail, string>({ query: (slug) => `/courses/${slug}`, providesTags: ['Courses'] }),
    // Giữ 30 giây để tải trước (hover) dùng được; mở lại sau đó vẫn lấy bản mới
    lesson: b.query<LessonFull, number>({ query: (id) => `/lessons/${id}`, keepUnusedDataFor: 30 }),
    attempt: b.mutation<{ is_correct: boolean | null; score: number | null; expected: unknown }, { lessonId: number; step_id: string; answer: unknown; duration_ms: number }>({
      query: ({ lessonId, ...data }) => ({ url: `/lessons/${lessonId}/attempts`, method: 'POST', data }), invalidatesTags: ['Progress'],
    }),
    complete: b.mutation<void, { lessonId: number; score: number }>({
      query: ({ lessonId, score }) => ({ url: `/lessons/${lessonId}/complete`, method: 'POST', data: { score } }), invalidatesTags: ['Courses', 'Progress'],
    }),
    assess: b.mutation<SpeechResult, FormData>({ query: (data) => ({ url: '/speech/assess', method: 'POST', data }), invalidatesTags: ['Progress'] }),
    explain: b.mutation<{ text: string }, number>({ query: (id) => ({ url: `/speech/${id}/explain`, method: 'POST' }) }),

    progress: b.query<Progress, void>({ query: () => '/me/progress', providesTags: ['Progress'] }),
    myFeedback: b.query<Feedback[], void>({ query: () => '/feedback/mine', providesTags: ['Feedback'] }),
    sendFeedback: b.mutation<Feedback, Partial<Feedback>>({ query: (data) => ({ url: '/feedback', method: 'POST', data }), invalidatesTags: ['Feedback'] }),
  }),
})

export const {
  useMeQuery, useLoginMutation, useRegisterMutation, useLogoutMutation, useLogoutAllMutation, useUpdateMeMutation, useUploadAvatarMutation, useDeleteAvatarMutation, useChangePasswordMutation,
  useCoursesQuery, useCourseQuery, useLessonQuery, useAttemptMutation, useCompleteMutation, useAssessMutation, useExplainMutation,
  useProgressQuery, useMyFeedbackQuery, useSendFeedbackMutation,
} = api
