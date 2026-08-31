// src/app/core/models/testing.model.ts

export type TestType = 'LOAD' | 'STRESS' | 'SPIKE' | 'SOAK';

export interface TestCampaign {
  id?: number;
  api: number;
  endpoint: number;
  name: string;
  test_type: TestType;
  number_of_users: number;
  spawn_rate: number;
  duration: number;
  status?: string;
  created_at?: string;
  
}