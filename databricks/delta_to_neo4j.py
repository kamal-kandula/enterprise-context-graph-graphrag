"""Databricks relationship ETL from Delta Lake to Neo4j."""
from __future__ import annotations

import os
from pyspark.sql import SparkSession, functions as F


def write_partition(rows):
    from neo4j import GraphDatabase
    uri = os.environ["NEO4J_URI"]
    username = os.environ["NEO4J_USERNAME"]
    password = os.environ["NEO4J_PASSWORD"]
    driver = GraphDatabase.driver(uri, auth=(username, password))
    query = """
    UNWIND $rows AS row
    MERGE (source:Entity {id: row.source})
    MERGE (target:Entity {id: row.target})
    MERGE (source)-[edge:RELATED {relation: row.relation}]->(target)
    SET edge.source_system = row.source_system
    """
    batch = []
    with driver.session() as session:
        for row in rows:
            batch.append({
                "source": row["source"], "target": row["target"],
                "relation": row["relation"], "source_system": row["source_system"],
            })
            if len(batch) >= 500:
                session.execute_write(lambda tx, values=batch: tx.run(query, rows=values).consume())
                batch = []
        if batch:
            session.execute_write(lambda tx, values=batch: tx.run(query, rows=values).consume())
    driver.close()


def main():
    spark = SparkSession.builder.appName("context-graph-delta-to-neo4j").getOrCreate()
    source_path = os.environ["RELATIONSHIP_DELTA_PATH"]
    relationships = (
        spark.read.format("delta").load(source_path)
        .select("source", "target", "relation")
        .where(
            F.col("source").isNotNull() & (F.length(F.trim("source")) > 0)
            & F.col("target").isNotNull() & (F.length(F.trim("target")) > 0)
            & F.col("relation").isNotNull() & (F.length(F.trim("relation")) > 0)
        )
        .dropDuplicates(["source", "target", "relation"])
        .withColumn("source_system", F.lit("databricks_delta"))
    )
    relationships.foreachPartition(write_partition)
    spark.stop()


if __name__ == "__main__":
    main()
