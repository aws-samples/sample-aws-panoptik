export interface Annotation {
  annotation_id: string;
  resource_arn: string;
  user_id: string;
  user_name: string;
  text: string;
  created_at: string;
  updated_at: string;
}

export interface AnnotationCreate {
  text: string;
}

export interface AnnotationUpdate {
  text: string;
}
