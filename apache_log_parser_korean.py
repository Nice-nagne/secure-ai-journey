# 라이브러리 임포트
import pandas as pd
import re
from datetime import datetime

# Apache 공통 로그 포맷 정규표현식 패턴
# 형식: IP - - [timestamp] "method URL protocol" status size
apache_log_pattern = re.compile(
    r'^(\S+) \S+ \S+ \[([\w:/]+\s[+\-]\d{4})\] "(\S+) (\S+) (\S+)" (\d{3}) (\d+|-)'
)

def parse_apache_log(log_line):
    """Apache 로그 한 줄을 파싱하여 추출된 필드 반환"""
    match = apache_log_pattern.match(log_line)
    if match:
        return {
            'IP주소': match.group(1),
            '타임스탬프': match.group(2),
            'HTTP메소드': match.group(3),
            'URL': match.group(4),
            '프로토콜': match.group(5),
            '상태코드': int(match.group(6)),
            '응답크기': match.group(7) if match.group(7) != '-' else 0
        }
    return None

def process_apache_logs(logfile_path):
    """Apache 로그 파일을 처리하여 구조화된 DataFrame 반환"""
    try:
        # 로그 파일을 한 줄씩 읽기 (최신 pandas 호환)
        with open(logfile_path, 'r', encoding='utf-8') as file:
            log_lines = [line.strip() for line in file.readlines() if line.strip()]
        
        # DataFrame으로 변환
        df_raw = pd.DataFrame(log_lines, columns=['로그라인'])
        
        print(f"==== 원본 로그 데이터: 처음 5줄 ====")
        print(df_raw.head())
        print(f"\n총 읽은 줄 수: {len(df_raw)}")
        
        # 각 로그 라인 파싱
        parsed_logs = []
        failed_lines = 0
        
        for idx, row in df_raw.iterrows():
            parsed = parse_apache_log(row['로그라인'])
            if parsed:
                parsed['줄번호'] = idx + 1
                parsed_logs.append(parsed)
            else:
                failed_lines += 1
        
        # 구조화된 DataFrame 생성
        if parsed_logs:
            df_structured = pd.DataFrame(parsed_logs)
            
            # 타임스탬프를 datetime으로 변환
            df_structured['날짜시간'] = pd.to_datetime(
                df_structured['타임스탬프'], 
                format='%d/%b/%Y:%H:%M:%S %z',
                errors='coerce'
            )
            
            # 응답크기를 숫자로 변환
            df_structured['응답크기'] = pd.to_numeric(
                df_structured['응답크기'], 
                errors='coerce'
            ).fillna(0)
            
            print(f"\n==== 파싱된 로그 데이터: 처음 5줄 ====")
            print(df_structured.head())
            print(f"\n성공적으로 파싱된 줄: {len(parsed_logs)}줄")
            print(f"파싱 실패한 줄: {failed_lines}줄")
            
            return df_structured
        else:
            print("파싱할 수 있는 줄이 없습니다. 로그 형식을 확인해주세요.")
            return None
            
    except FileNotFoundError:
        print(f"오류: 파일 '{logfile_path}'를 찾을 수 없습니다.")
        return None
    except Exception as e:
        print(f"파일 처리 중 오류 발생: {e}")
        return None

def analyze_logs(df):
    """파싱된 로그 데이터에 대한 기본 분석 수행"""
    if df is None or df.empty:
        return
    
    print("\n==== 로그 분석 결과 ====")
    print(f"날짜 범위: {df['날짜시간'].min()} ~ {df['날짜시간'].max()}")
    print(f"고유 IP 주소 수: {df['IP주소'].nunique()}개")
    print(f"총 요청 수: {len(df)}개")
    
    print("\n--- 상위 10개 IP 주소 ---")
    print(df['IP주소'].value_counts().head(10))
    
    print("\n--- HTTP 상태 코드 분포 ---")
    status_counts = df['상태코드'].value_counts().sort_index()
    for status, count in status_counts.items():
        status_desc = get_status_description(status)
        print(f"{status} ({status_desc}): {count}회")
    
    print("\n--- HTTP 메소드 분포 ---")
    print(df['HTTP메소드'].value_counts())
    
    print("\n--- 가장 많이 요청된 상위 10개 URL ---")
    print(df['URL'].value_counts().head(10))
    
    print("\n--- 응답 크기 통계 ---")
    print(f"평균 응답 크기: {df['응답크기'].mean():.2f} bytes")
    print(f"총 전송된 데이터: {df['응답크기'].sum():,} bytes")

def get_status_description(status_code):
    """HTTP 상태 코드에 대한 설명 반환"""
    status_descriptions = {
        200: "성공",
        301: "영구 이동",
        302: "임시 이동", 
        304: "변경되지 않음",
        400: "잘못된 요청",
        401: "인증 필요",
        403: "접근 금지",
        404: "페이지를 찾을 수 없음",
        500: "내부 서버 오류",
        502: "잘못된 게이트웨이",
        503: "서비스 이용 불가"
    }
    return status_descriptions.get(status_code, "기타")

def create_sample_log():
    """테스트용 샘플 로그 파일 생성"""
    sample_logs = [
        '192.168.1.1 - - [10/Oct/2023:13:55:36 +0900] "GET /index.html HTTP/1.1" 200 2326',
        '192.168.1.2 - - [10/Oct/2023:13:55:37 +0900] "POST /login HTTP/1.1" 200 1234',
        '192.168.1.3 - - [10/Oct/2023:13:55:38 +0900] "GET /about.html HTTP/1.1" 404 512',
        '192.168.1.1 - - [10/Oct/2023:13:55:39 +0900] "GET /style.css HTTP/1.1" 200 8960',
        '192.168.1.4 - - [10/Oct/2023:13:55:40 +0900] "GET /admin HTTP/1.1" 403 256'
    ]
    
    with open('apache_logs.log', 'w', encoding='utf-8') as f:
        for log in sample_logs:
            f.write(log + '\n')
    print("샘플 로그 파일 'apache_logs.log'가 생성되었습니다.")

# END of APACHE PARSER by Claude

# 메인 실행 부분
if __name__ == "__main__":
    logfile_path = 'access_short1.log'
    
    # 샘플 로그 파일 생성 (실제 파일이 없는 경우)
    import os
    if not os.path.exists(logfile_path):
        print("로그 파일이 없어서 샘플 파일을 생성합니다.")
        create_sample_log()
    
    # 로그 파일 처리
    df_parsed = process_apache_logs(logfile_path)
    
    # 파싱이 성공한 경우 분석 수행
    if df_parsed is not None:
        analyze_logs(df_parsed)
        
        # 파싱된 데이터를 CSV로 저장
        output_file = 'parsed_apache_logs.csv'
        df_parsed.to_csv(output_file, index=False, encoding='utf-8-sig')
        print(f"\n파싱된 데이터가 저장되었습니다: {output_file}")